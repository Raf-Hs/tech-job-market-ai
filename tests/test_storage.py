"""Unit tests for the Bronze storage layer.

The storage module resolves paths through the cached settings object, so each
test points TECH_JOBS_DATA_DIR at a temporary directory and clears the cache.
"""

from __future__ import annotations

import json

import pandas as pd
import pytest

from tech_jobs.config import get_settings
from tech_jobs.storage import (
    append_manifest,
    latest_snapshot,
    read_bronze,
    source_run,
    write_bronze,
)


@pytest.fixture()
def bronze_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("TECH_JOBS_DATA_DIR", str(tmp_path))
    get_settings.cache_clear()
    yield tmp_path / "bronze"
    get_settings.cache_clear()


def _frame() -> pd.DataFrame:
    return pd.DataFrame({"id": [1, 2, 3], "title": ["a", "b", "c"]})


def test_write_bronze_creates_snapshot_latest_and_manifest(bronze_dir):
    result = write_bronze(
        _frame(), "demo", "items", source_url="https://example.org/data",
        snapshot_date="2026-01-02", key_cols=["id"],
    )
    assert result.rows == 3
    assert (bronze_dir / "demo" / "items" / "latest" / "part-000.parquet").exists()
    snapshot = bronze_dir / "demo" / "items" / "snapshot_date=2026-01-02" / "part-000.parquet"
    assert snapshot.exists()

    stored = pd.read_parquet(snapshot)
    for column in ("_ingested_at", "_source_id", "_source_url", "_batch_id",
                   "_pipeline_version", "_record_hash"):
        assert column in stored.columns
    assert set(stored["_source_id"]) == {"demo"}
    assert set(stored["_source_url"]) == {"https://example.org/data"}

    manifest = get_settings().quality_dir / "ingestion_manifest.jsonl"
    record = json.loads(manifest.read_text(encoding="utf-8").splitlines()[-1])
    assert record["event"] == "write"
    assert record["rows"] == 3
    assert record["sha256"] == result.sha256
    assert record["null_count"] == 0
    assert record["column_count"] == 2
    assert record["schema_hash"] == result.schema_hash

    dataset_manifest = json.loads(
        (bronze_dir / "demo" / "items" / "_manifest.json").read_text(encoding="utf-8")
    )
    assert dataset_manifest["latest"]["batch_id"] == result.batch_id
    assert dataset_manifest["latest"]["rows"] == 3
    assert len(dataset_manifest["writes"]) == 1


def test_second_write_moves_latest_but_keeps_history(bronze_dir):
    first = write_bronze(_frame(), "demo", "items", snapshot_date="2026-01-02")
    second = write_bronze(
        pd.DataFrame({"id": [9], "title": ["new"]}), "demo", "items",
        snapshot_date="2026-01-03",
    )
    latest = pd.read_parquet(bronze_dir / "demo" / "items" / "latest" / "part-000.parquet")
    assert len(latest) == 1  # the pointer now shows the new batch
    assert latest["_batch_id"].iloc[0] == second.batch_id

    dataset_manifest = json.loads(
        (bronze_dir / "demo" / "items" / "_manifest.json").read_text(encoding="utf-8")
    )
    assert dataset_manifest["latest"]["batch_id"] == second.batch_id
    assert len(dataset_manifest["writes"]) == 2

    # The old snapshot is immutable and still on disk.
    old = pd.read_parquet(
        bronze_dir / "demo" / "items" / "snapshot_date=2026-01-02" / "part-000.parquet"
    )
    assert len(old) == 3
    assert old["_batch_id"].iloc[0] == first.batch_id


def test_record_hash_is_deterministic_with_key_columns(bronze_dir):
    a = write_bronze(_frame(), "demo", "items", snapshot_date="2026-01-02", key_cols=["id"])
    b = write_bronze(_frame(), "demo", "items", snapshot_date="2026-01-02", key_cols=["id"])
    ha = pd.read_parquet(a.path)["_record_hash"].tolist()
    hb = pd.read_parquet(b.path)["_record_hash"].tolist()
    assert ha == hb
    assert len(set(ha)) == 3


def test_write_bronze_reports_duplicates_and_nulls(bronze_dir):
    frame = pd.DataFrame({"id": [1, 1, 2], "value": ["a", None, "c"]})
    result = write_bronze(frame, "demo", "items", snapshot_date="2026-01-02", key_cols=["id"])
    assert result.rows == 3
    assert result.duplicate_count == 1
    assert result.null_count == 1
    assert result.column_count == 2
    assert result.schema_hash

    manifest = get_settings().quality_dir / "ingestion_manifest.jsonl"
    record = json.loads(manifest.read_text(encoding="utf-8").splitlines()[-1])
    assert record["duplicate_count"] == 1
    assert record["null_count"] == 1


def test_partitioned_write_does_not_publish_latest(bronze_dir):
    write_bronze(_frame(), "demo", "items", partition={"year": 2026})
    assert (bronze_dir / "demo" / "items" / "year=2026" / "part-000.parquet").exists()
    assert not (bronze_dir / "demo" / "items" / "latest").exists()


def test_latest_snapshot_returns_max(bronze_dir):
    write_bronze(_frame(), "demo", "items", snapshot_date="2026-01-02")
    write_bronze(_frame(), "demo", "items", snapshot_date="2026-03-04")
    assert latest_snapshot("demo", "items") == "2026-03-04"
    assert latest_snapshot("demo", "missing") is None


def test_read_bronze_roundtrip_and_missing(bronze_dir):
    write_bronze(_frame(), "demo", "items", snapshot_date="2026-01-02")
    loaded = read_bronze("demo", "items", columns=["id", "title"])
    assert sorted(loaded["id"].tolist()) == [1, 2, 3]
    missing = read_bronze("demo", "missing")
    assert missing.empty


def test_source_run_records_success(bronze_dir):
    with source_run("demo", ["items"]) as rec:
        rec.add_rows(5)
    manifest = get_settings().quality_dir / "ingestion_manifest.jsonl"
    record = json.loads(manifest.read_text(encoding="utf-8").splitlines()[-1])
    assert record["event"] == "run"
    assert record["status"] == "success"
    assert record["rows"] == 5


def test_source_run_records_failure(bronze_dir):
    with pytest.raises(RuntimeError):
        with source_run("demo", ["items"]):
            raise RuntimeError("boom")
    manifest = get_settings().quality_dir / "ingestion_manifest.jsonl"
    record = json.loads(manifest.read_text(encoding="utf-8").splitlines()[-1])
    assert record["status"] == "failed"
    assert "boom" in record["error"]


def test_append_manifest_is_jsonl(bronze_dir):
    append_manifest({"event": "custom", "value": 1})
    append_manifest({"event": "custom", "value": 2})
    path = get_settings().quality_dir / "ingestion_manifest.jsonl"
    lines = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert [line["value"] for line in lines] == [1, 2]
