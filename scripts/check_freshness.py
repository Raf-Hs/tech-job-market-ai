"""Check Bronze snapshot freshness against the configured threshold.

Usage (from the repository root):
    python scripts/check_freshness.py
    python scripts/check_freshness.py --max-age-hours 24 --warn-only
    python scripts/check_freshness.py --json

Exit code 1 when any dataset is stale or unknown, unless --warn-only is set.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tech_jobs.config import get_settings  # noqa: E402
from tech_jobs.freshness import evaluate_freshness, load_manifest_entries  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    settings = get_settings()
    parser = argparse.ArgumentParser(description="Check Bronze freshness")
    parser.add_argument(
        "--max-age-hours",
        type=float,
        default=float(settings.quality.get("freshness_hours", 48)),
    )
    parser.add_argument("--bronze-dir", default=str(settings.bronze_dir))
    parser.add_argument(
        "--manifest", default=str(settings.quality_dir / "ingestion_manifest.jsonl")
    )
    parser.add_argument("--json", action="store_true", help="Machine-readable output")
    parser.add_argument("--warn-only", action="store_true", help="Never exit non-zero")
    args = parser.parse_args(argv)

    entries = load_manifest_entries(Path(args.bronze_dir), Path(args.manifest))
    if not entries:
        print("No Bronze snapshots found. Run the ingestion pipeline first.")
        return 0 if args.warn_only else 1

    now = datetime.now(timezone.utc)
    records = evaluate_freshness(entries, now, args.max_age_hours)
    counts = {status: sum(1 for r in records if r.status == status)
              for status in ("fresh", "stale", "unknown")}

    if args.json:
        print(json.dumps(
            {
                "checked_at": now.isoformat(),
                "max_age_hours": args.max_age_hours,
                "counts": counts,
                "datasets": [r.__dict__ for r in records],
            },
            indent=2,
        ))
    else:
        print(f"Freshness threshold: {args.max_age_hours}h "
              f"(fresh={counts['fresh']} stale={counts['stale']} unknown={counts['unknown']})")
        for record in records:
            age = "?" if record.age_hours is None else f"{record.age_hours:.1f}h"
            print(f"{record.status:8s} {record.source:24s} {record.dataset:28s} age={age}")

    bad = counts["stale"] + counts["unknown"]
    if bad and not args.warn_only:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
