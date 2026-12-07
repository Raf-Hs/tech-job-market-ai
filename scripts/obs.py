"""Observability CLI, independent of the dashboard.

Commands (from the repository root):
    python scripts/obs.py status
    python scripts/obs.py history --limit 20
    python scripts/obs.py datasets --source hackernews_whoishiring
    python scripts/obs.py sources
    python scripts/obs.py quality --limit 20
    python scripts/obs.py anomalies --severity critical
    python scripts/obs.py collect-manifest
    python scripts/obs.py collect-dbt
    python scripts/obs.py detect --fail-on critical
    python scripts/obs.py refresh-health
    python scripts/obs.py prune --days 730

Every command accepts --json for machine-readable output and --database to
point at another DuckDB file, so it also works without the dashboard.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

from tech_jobs.config import get_settings  # noqa: E402
from tech_jobs.observability import (  # noqa: E402
    active_anomalies,
    collect_dbt_results,
    collect_manifest,
    dataset_health,
    detect_anomalies,
    prune,
    quality_history,
    reconcile_stale_runs,
    refresh_source_health,
    run_history,
    source_health,
    summary,
)

SEVERITY_ORDER = {"info": 0, "warning": 1, "critical": 2}


def _print(data: pd.DataFrame, as_json: bool) -> None:
    if as_json:
        print(data.to_json(orient="records", date_format="iso", indent=2))
    elif data.empty:
        print("No rows.")
    else:
        print(data.to_string(index=False))


def _fail_on_exit(anomalies: pd.DataFrame, level: str) -> int:
    if level == "never" or anomalies.empty:
        return 0
    threshold = SEVERITY_ORDER[level]
    worst = anomalies["severity"].map(SEVERITY_ORDER).max()
    return 2 if worst >= threshold else 0


def main(argv: list[str] | None = None) -> int:
    settings = get_settings()
    parser = argparse.ArgumentParser(description="Pipeline observability")
    parser.add_argument("--database", default=str(settings.warehouse))
    parser.add_argument("--json", action="store_true", help="Machine-readable output")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("status", help="Latest summary")
    history = sub.add_parser("history", help="Pipeline execution history")
    history.add_argument("--limit", type=int, default=20)

    datasets = sub.add_parser("datasets", help="Latest health per dataset")
    datasets.add_argument("--source")
    datasets.add_argument("--dataset")

    sub.add_parser("sources", help="Source health")

    quality = sub.add_parser("quality", help="Quality history by run")
    quality.add_argument("--limit", type=int, default=20)

    anomalies = sub.add_parser("anomalies", help="Active anomalies")
    anomalies.add_argument("--days", type=int)
    anomalies.add_argument("--severity", choices=["info", "warning", "critical"])
    anomalies.add_argument("--fail-on", choices=["never", "warning", "critical"], default="never")

    manifest = sub.add_parser("collect-manifest", help="Import historical ingestion manifest")
    manifest.add_argument("--manifest", default=str(settings.quality_dir / "ingestion_manifest.jsonl"))

    dbt = sub.add_parser("collect-dbt", help="Import dbt test results")
    dbt.add_argument("--run-results", default=str(settings.project_root / "dbt_project" / "target" / "run_results.json"))
    dbt.add_argument("--manifest", default=str(settings.project_root / "dbt_project" / "target" / "manifest.json"))
    dbt.add_argument("--run-id", help="Attach the quality results to an existing run")

    detect = sub.add_parser("detect", help="Detect anomalies")
    detect.add_argument("--run-id")
    detect.add_argument("--fail-on", choices=["never", "warning", "critical"], default="never")

    sub.add_parser("refresh-health", help="Recompute source health")

    prune_cmd = sub.add_parser("prune", help="Delete history older than the retention window")
    prune_cmd.add_argument("--days", type=int)

    reconcile = sub.add_parser("reconcile", help="Mark abandoned 'running' runs as failed")
    reconcile.add_argument("--hours", type=float, default=6)

    args = parser.parse_args(argv)

    if args.command == "status":
        data = summary(args.database)
        if args.json:
            print(json.dumps(data, default=str, indent=2))
        else:
            for key, value in data.items():
                print(f"{key:28s} {value}")
        return 0

    if args.command == "history":
        _print(run_history(args.database, args.limit), args.json)
        return 0

    if args.command == "datasets":
        frame = dataset_health(args.database)
        if args.source and not frame.empty:
            frame = frame[frame["source_name"] == args.source]
        if args.dataset and not frame.empty:
            frame = frame[frame["dataset_name"] == args.dataset]
        _print(frame, args.json)
        return 0

    if args.command == "sources":
        _print(source_health(args.database), args.json)
        return 0

    if args.command == "quality":
        _print(quality_history(args.database, args.limit), args.json)
        return 0

    if args.command == "anomalies":
        frame = active_anomalies(args.database, args.days, args.severity)
        _print(frame, args.json)
        return _fail_on_exit(frame, args.fail_on)

    if args.command == "collect-manifest":
        result = collect_manifest(args.manifest, args.database)
        print(json.dumps(result, indent=2))
        return 0

    if args.command == "collect-dbt":
        result = collect_dbt_results(args.run_results, args.manifest, args.database, args.run_id)
        print(json.dumps(result, indent=2))
        return 0

    if args.command == "detect":
        found = detect_anomalies(args.database, args.run_id)
        frame = pd.DataFrame(found)
        _print(frame, args.json)
        if frame.empty:
            return 0
        return _fail_on_exit(frame, args.fail_on)

    if args.command == "refresh-health":
        print(json.dumps({"sources_refreshed": refresh_source_health(args.database)}, indent=2))
        return 0

    if args.command == "prune":
        print(json.dumps(prune(args.database, args.days), indent=2))
        return 0

    if args.command == "reconcile":
        print(json.dumps(
            {"runs_reconciled": reconcile_stale_runs(args.database, args.hours)}, indent=2
        ))
        return 0

    parser.error(f"Unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
