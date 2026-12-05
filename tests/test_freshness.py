"""Unit tests for Bronze freshness evaluation."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from tech_jobs.freshness import (
    evaluate_freshness,
    load_manifest_entries,
    parse_timestamp,
)

NOW = datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc)


def test_parse_timestamp_accepts_z_and_naive():
    assert parse_timestamp("2026-12-04T10:00:00Z") == datetime(
        2026, 12, 4, 10, 0, tzinfo=timezone.utc
    )
    naive = parse_timestamp("2026-12-04T10:00:00")
    assert naive is not None and naive.tzinfo is not None
    assert parse_timestamp(None) is None
    assert parse_timestamp("not-a-date") is None


def test_evaluate_classifies_fresh_stale_unknown():
    entries = [
        {"source": "a", "dataset": "fresh", "written_at": "2026-12-04T10:00:00Z"},
        {"source": "b", "dataset": "stale", "written_at": "2026-12-01T10:00:00Z"},
        {"source": "c", "dataset": "unknown", "written_at": None},
    ]
    records = evaluate_freshness(entries, NOW, max_age_hours=48)
    by_dataset = {r.dataset: r for r in records}
    assert by_dataset["fresh"].status == "fresh"
    assert by_dataset["fresh"].age_hours == 2.0
    assert by_dataset["stale"].status == "stale"
    assert by_dataset["unknown"].status == "unknown"
    # Stale and unknown are listed before fresh.
    assert [r.dataset for r in records][-1] == "fresh"


def test_evaluate_boundary_is_inclusive():
    entries = [{"source": "a", "dataset": "d",
                "written_at": (NOW - timedelta(hours=48)).isoformat()}]
    assert evaluate_freshness(entries, NOW, 48)[0].status == "fresh"
    assert evaluate_freshness(entries, NOW, 47.9)[0].status == "stale"


def test_load_prefers_dataset_manifest_and_falls_back(tmp_path: Path):
    bronze = tmp_path / "bronze"
    dataset_dir = bronze / "src" / "ds"
    dataset_dir.mkdir(parents=True)
    (dataset_dir / "_manifest.json").write_text(json.dumps({
        "latest": {"source": "src", "dataset": "ds", "written_at": "2026-12-04T10:00:00Z"}
    }), encoding="utf-8")

    global_manifest = tmp_path / "ingestion_manifest.jsonl"
    lines = [
        {"event": "write", "source": "src", "dataset": "ds",
         "written_at": "2026-01-01T00:00:00Z"},
        {"event": "write", "source": "other", "dataset": "legacy",
         "written_at": "2026-12-03T00:00:00Z"},
        {"event": "run", "source": "ignored", "dataset": "ignored"},
    ]
    global_manifest.write_text(
        "\n".join(json.dumps(line) for line in lines), encoding="utf-8"
    )

    entries = load_manifest_entries(bronze, global_manifest)
    by_key = {(e["source"], e["dataset"]): e for e in entries}
    assert by_key[("src", "ds")]["written_at"] == "2026-12-04T10:00:00Z"
    assert by_key[("other", "legacy")]["written_at"] == "2026-12-03T00:00:00Z"
    assert ("ignored", "ignored") not in by_key
