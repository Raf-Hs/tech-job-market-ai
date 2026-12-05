"""Bronze freshness evaluation.

The bronze layer records every write in two places: an append-only global
manifest (data/quality/ingestion_manifest.jsonl) and a per-dataset
_manifest.json. This module turns those records into freshness statuses that
the CLI, Airflow and tests can share.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class FreshnessRecord:
    source: str
    dataset: str
    written_at: str | None
    age_hours: float | None
    status: str  # fresh | stale | unknown


def parse_timestamp(value: object) -> datetime | None:
    if value is None or str(value).strip() == "":
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def evaluate_freshness(
    entries: Iterable[dict],
    now: datetime,
    max_age_hours: float,
) -> list[FreshnessRecord]:
    """Classify manifest entries as fresh, stale or unknown.

    A record is stale when its age strictly exceeds max_age_hours. Entries
    without a parseable timestamp are unknown, never silently fresh.
    """
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    now = now.astimezone(timezone.utc)

    records: list[FreshnessRecord] = []
    for entry in entries:
        written_at = entry.get("written_at")
        timestamp = parse_timestamp(written_at)
        if timestamp is None:
            age = None
            status = "unknown"
        else:
            age = round((now - timestamp).total_seconds() / 3600.0, 2)
            status = "fresh" if age <= max_age_hours else "stale"
        records.append(
            FreshnessRecord(
                source=str(entry.get("source", "")),
                dataset=str(entry.get("dataset", "")),
                written_at=str(written_at) if written_at else None,
                age_hours=age,
                status=status,
            )
        )
    order = {"stale": 0, "unknown": 1, "fresh": 2}
    return sorted(records, key=lambda r: (order[r.status], r.source, r.dataset))


def load_manifest_entries(
    bronze_dir: Path,
    global_manifest: Path | None = None,
) -> list[dict]:
    """Collect the latest write entry per dataset.

    Per-dataset manifests take precedence. Datasets written before those
    manifests existed fall back to the last write in the global manifest.
    """
    entries: dict[tuple[str, str], dict] = {}
    if bronze_dir.exists():
        for path in sorted(bronze_dir.glob("*/*/_manifest.json")):
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                continue
            latest = payload.get("latest") or {}
            if latest:
                entries[(str(latest.get("source")), str(latest.get("dataset")))] = latest

    if global_manifest and global_manifest.exists():
        for line in global_manifest.read_text(encoding="utf-8").splitlines():
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            if record.get("event") != "write":
                continue
            key = (str(record.get("source")), str(record.get("dataset")))
            if key not in entries:
                entries[key] = record
    return list(entries.values())
