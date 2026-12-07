"""Tests for the observability layer.

All scenarios use controlled fixtures in a temporary DuckDB database. No test
claims a production incident; anomaly rules are exercised with synthetic
history that is clearly constructed here.
"""

from __future__ import annotations

import importlib.util
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import duckdb
import pytest

from tech_jobs import observability as obs

ROOT = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location("obs_cli", ROOT / "scripts" / "obs.py")
obs_cli = importlib.util.module_from_spec(_SPEC)
assert _SPEC.loader is not None
_SPEC.loader.exec_module(obs_cli)


def _now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None, microsecond=0)


@pytest.fixture()
def db(tmp_path: Path) -> Path:
    return tmp_path / "obs.duckdb"


def _seed_history(db: Path, dataset: str, values: list[float], source: str = "demo",
                  schema_hashes: list[str] | None = None,
                  days_ago: list[float] | None = None) -> None:
    for i, value in enumerate(values):
        run = f"hist-{dataset}-{i}"
        obs.start_run("demo_pipeline", db_path=db, run_id=run)
        obs.finish_run(run, "success", db_path=db)
        written = _now() - timedelta(days=(days_ago[i] if days_ago else 30))
        obs.record_dataset_writes(run, [{
            "source": source,
            "dataset": dataset,
            "batch_id": f"batch-{i}",
            "rows": value,
            "written_at": written.isoformat(),
            "schema_hash": (schema_hashes[i] if schema_hashes else "schema-v1"),
            "duplicate_count": 0,
            "null_count": 0,
            "column_count": 4,
        }], db_path=db)


def _current(db: Path, dataset: str, value: float, source: str = "demo",
             schema_hash: str = "schema-v1", duplicate_count: int = 0,
             null_count: int = 0, column_count: int = 4,
             written_days_ago: float = 0) -> str:
    run = f"current-{dataset}"
    obs.start_run("demo_pipeline", db_path=db, run_id=run)
    obs.finish_run(run, "success", db_path=db)
    written = _now() - timedelta(days=written_days_ago)
    obs.record_dataset_writes(run, [{
        "source": source,
        "dataset": dataset,
        "batch_id": "current-batch",
        "rows": value,
        "written_at": written.isoformat(),
        "schema_hash": schema_hash,
        "duplicate_count": duplicate_count,
        "null_count": null_count,
        "column_count": column_count,
    }], db_path=db)
    return run


def _by_type(found: list[dict], anomaly_type: str) -> list[dict]:
    return [a for a in found if a["anomaly_type"] == anomaly_type]


# ---------------------------------------------------------------------------
# Run registry
# ---------------------------------------------------------------------------


def test_successful_run_registration(db: Path):
    run = obs.start_run("pipeline_x", db_path=db, metadata={"k": "v"})
    obs.finish_run(run, "success", db_path=db, sources_attempted=2,
                   sources_succeeded=2)
    history = obs.run_history(db)
    row = history[history["run_id"] == run].iloc[0]
    assert row["pipeline_name"] == "pipeline_x"
    assert row["execution_status"] == "success"
    assert row["completed_at"] is not None
    assert row["sources_attempted"] == 2
    assert row["git_commit"]  # the repository has a commit


def test_failed_run_registration(db: Path):
    run = obs.start_run("pipeline_x", db_path=db)
    obs.finish_run(run, "failed", db_path=db, error=ValueError("boom"))
    row = obs.run_history(db).iloc[0]
    assert row["execution_status"] == "failed"
    assert row["error_type"] == "ValueError"
    assert "boom" in row["error_message"]


def test_duplicate_run_prevention(db: Path):
    obs.start_run("pipeline_x", db_path=db, run_id="fixed-run")
    obs.start_run("pipeline_x", db_path=db, run_id="fixed-run")
    obs.finish_run("fixed-run", "success", db_path=db)
    con = duckdb.connect(str(db))
    try:
        assert con.execute(
            "select count(*) from observability.pipeline_runs where run_id = 'fixed-run'"
        ).fetchone()[0] == 1
    finally:
        con.close()


def test_invalid_status_is_rejected(db: Path):
    run = obs.start_run("pipeline_x", db_path=db)
    with pytest.raises(ValueError):
        obs.finish_run(run, "exploded", db_path=db)


# ---------------------------------------------------------------------------
# Dataset metrics and source health
# ---------------------------------------------------------------------------


def test_dataset_metric_persistence_and_idempotency(db: Path):
    write = {
        "source": "demo", "dataset": "items", "batch_id": "b1", "rows": 10,
        "written_at": _now().isoformat(), "schema_hash": "h1",
        "duplicate_count": 1, "null_count": 2, "column_count": 5,
    }
    obs.record_dataset_writes("run-1", [write], db_path=db)
    obs.record_dataset_writes("run-1", [write], db_path=db)  # same natural key
    health = obs.dataset_health(db)
    assert len(health) == 1
    row = health.iloc[0]
    assert row["records_written"] == 10
    assert row["duplicate_count"] == 1
    assert row["schema_hash"] == "h1"


def test_source_health_consecutive_failures(db: Path):
    base = _now() - timedelta(days=3)
    obs.record_source_event("r1", "demo", "success", db_path=db,
                            started_at=base, finished_at=base + timedelta(minutes=1),
                            rows_written=100)
    obs.record_source_event("r2", "demo", "failed", db_path=db,
                            started_at=base + timedelta(days=1),
                            finished_at=base + timedelta(days=1, minutes=1),
                            error=RuntimeError("network"))
    obs.record_source_event("r3", "demo", "failed", db_path=db,
                            started_at=base + timedelta(days=2),
                            finished_at=base + timedelta(days=2, minutes=1),
                            error=RuntimeError("network"))
    obs.refresh_source_health(db)
    health = obs.source_health(db)
    row = health[health["source_name"] == "demo"].iloc[0]
    assert row["consecutive_failures"] == 2
    assert row["last_status"] == "failed"
    assert row["last_success_at"] == base
    assert row["rows_last_run"] == 100


def test_summary_counts_runs_and_quality(db: Path):
    run = obs.start_run("pipeline_x", db_path=db)
    obs.finish_run(run, "success", db_path=db)
    bad = obs.start_run("pipeline_x", db_path=db)
    obs.finish_run(bad, "failed", db_path=db, error=RuntimeError("x"))
    summary = obs.summary(db)
    assert summary["runs"] == 2
    assert summary["successes"] == 1
    assert summary["failures"] == 1
    assert summary["success_rate"] == 0.5


# ---------------------------------------------------------------------------
# Anomaly detection
# ---------------------------------------------------------------------------


def test_zero_records_anomaly(db: Path):
    _seed_history(db, "items", [100, 100, 100])
    run = _current(db, "items", 0)
    found = obs.detect_anomalies(db, run_id=run)
    zero = _by_type(found, "zero_records")
    assert len(zero) == 1
    assert zero[0]["severity"] == "critical"
    assert zero[0]["expected_high"] == 100


def test_volume_drop_and_spike_anomalies(db: Path):
    _seed_history(db, "items", [100, 100, 100])
    dropped = obs.detect_anomalies(db, run_id=_current(db, "items", 10))
    assert _by_type(dropped, "volume_drop")[0]["severity"] == "critical"

    _seed_history(db, "other", [100, 100, 100])
    spiked = obs.detect_anomalies(db, run_id=_current(db, "other", 190))
    assert _by_type(spiked, "volume_spike")[0]["severity"] == "critical"


def test_minimum_history_is_required(db: Path):
    _seed_history(db, "items", [100])  # one run only
    run = _current(db, "items", 10)
    found = obs.detect_anomalies(db, run_id=run)
    assert _by_type(found, "volume_drop") == []


def test_threshold_overrides_change_severity(db: Path):
    _seed_history(db, "items", [100, 100, 100])
    run = _current(db, "items", 40)  # 60% drop
    default = _by_type(obs.detect_anomalies(db, run_id=run), "volume_drop")
    assert default and default[0]["severity"] == "warning"

    relaxed = _by_type(obs.detect_anomalies(
        db, run_id=run, overrides={"volume_warn_pct": 0.7, "volume_critical_pct": 0.9}
    ), "volume_drop")
    assert relaxed == []

    strict = _by_type(obs.detect_anomalies(
        db, run_id=run, overrides={"volume_warn_pct": 0.1, "volume_critical_pct": 0.5}
    ), "volume_drop")
    assert strict and strict[0]["severity"] == "critical"


def test_schema_change_anomaly(db: Path):
    _seed_history(db, "items", [100, 100, 100], schema_hashes=["h1", "h1", "h1"])
    run = _current(db, "items", 100, schema_hash="h2")
    found = _by_type(obs.detect_anomalies(db, run_id=run), "schema_change")
    assert len(found) == 1
    assert found[0]["severity"] == "warning"
    assert json.loads(found[0]["details_json"])["current"] == "h2"


def test_stale_dataset_anomaly(db: Path):
    _seed_history(db, "items", [100, 100, 100])
    run = _current(db, "items", 100, written_days_ago=10)  # 240h
    found = _by_type(obs.detect_anomalies(db, run_id=run), "stale_dataset")
    assert found and found[0]["severity"] == "critical"
    assert found[0]["expected_high"] == 48


def test_duplicate_and_null_rate_anomalies(db: Path):
    _seed_history(db, "items", [100, 100, 100])
    run = _current(db, "items", 100, duplicate_count=25)
    found = _by_type(obs.detect_anomalies(db, run_id=run), "duplicate_rate")
    assert found and found[0]["severity"] == "critical"

    _seed_history(db, "other", [100, 100, 100])
    run = _current(db, "other", 100, null_count=150, column_count=4)  # 37.5% of cells
    found = _by_type(obs.detect_anomalies(db, run_id=run), "null_rate")
    assert found and found[0]["severity"] == "warning"


def test_detection_is_idempotent(db: Path):
    _seed_history(db, "items", [100, 100, 100])
    run = _current(db, "items", 10)
    obs.detect_anomalies(db, run_id=run)
    obs.detect_anomalies(db, run_id=run)
    con = duckdb.connect(str(db), read_only=True)
    try:
        count = con.execute(
            "select count(*) from observability.anomalies where run_id = ?", [run]
        ).fetchone()[0]
    finally:
        con.close()
    assert count == 1


# ---------------------------------------------------------------------------
# dbt quality history
# ---------------------------------------------------------------------------


def _write_dbt_artifacts(tmp_path: Path) -> tuple[Path, Path]:
    run_results = {
        "metadata": {
            "invocation_id": "abc123def456",
            "generated_at": "2026-12-06T12:00:00Z",
            "dbt_version": "test",
        },
        "elapsed_time": 5.0,
        "results": [
            {
                "unique_id": "test.tech_jobs.not_null_items_id.aaa",
                "status": "fail", "failures": 2, "execution_time": 0.1,
                "message": "2 rows failed",
            },
            {
                "unique_id": "test.tech_jobs.unique_items_id.bbb",
                "status": "pass", "failures": 0, "execution_time": 0.1,
                "message": "",
            },
        ],
    }
    manifest = {
        "nodes": {
            "test.tech_jobs.not_null_items_id.aaa": {
                "name": "not_null_items_id",
                "attached_node": "model.tech_jobs.items",
                "config": {"severity": "error"},
                "test_metadata": {"name": "not_null"},
            },
            "test.tech_jobs.unique_items_id.bbb": {
                "name": "unique_items_id",
                "attached_node": "model.tech_jobs.items",
                "config": {"severity": "error"},
                "test_metadata": {"name": "unique"},
            },
        }
    }
    run_results_path = tmp_path / "run_results.json"
    manifest_path = tmp_path / "manifest.json"
    run_results_path.write_text(json.dumps(run_results), encoding="utf-8")
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    return run_results_path, manifest_path


def test_collect_dbt_quality_history(db: Path, tmp_path: Path):
    run_results, manifest = _write_dbt_artifacts(tmp_path)
    result = obs.collect_dbt_results(run_results, manifest, db_path=db)
    assert result["tests"] == 2
    assert result["failures"] == 1
    assert result["run_id"] == "dbt-abc123def456"

    quality = obs.quality_history(db)
    row = quality.iloc[0]
    assert row["checks"] == 2
    assert row["failed"] == 1
    assert row["passed"] == 1

    run = obs.run_history(db)
    assert run.iloc[0]["execution_status"] == "failed"


def test_quality_failure_becomes_critical_anomaly(db: Path, tmp_path: Path):
    run_results, manifest = _write_dbt_artifacts(tmp_path)
    result = obs.collect_dbt_results(run_results, manifest, db_path=db)
    found = obs.detect_anomalies(db, run_id=result["run_id"])
    quality = _by_type(found, "quality_check")
    assert len(quality) == 1
    assert quality[0]["severity"] == "critical"
    assert "not_null" in quality[0]["message"]


# ---------------------------------------------------------------------------
# Manifest import
# ---------------------------------------------------------------------------


def test_collect_manifest_imports_runs_and_writes(db: Path, tmp_path: Path):
    manifest = tmp_path / "ingestion_manifest.jsonl"
    start = "2026-12-01T10:00:00Z"
    end = "2026-12-01T10:05:00Z"
    written = "2026-12-01T10:02:00Z"
    lines = [
        {"event": "run", "source": "demo", "batch_id": "run-batch",
         "datasets": ["items"], "started_at": start, "finished_at": end,
         "rows": 10, "status": "success", "error": None},
        {"event": "write", "source": "demo", "dataset": "items",
         "batch_id": "write-batch", "rows": 10, "written_at": written,
         "columns": ["id"], "snapshot_date": "2026-12-01"},
    ]
    manifest.write_text("\n".join(json.dumps(line) for line in lines), encoding="utf-8")
    result = obs.collect_manifest(manifest, db_path=db)
    assert result == {"runs": 1, "writes": 1}

    history = obs.run_history(db)
    assert len(history) == 1
    assert history.iloc[0]["execution_environment"] == "imported-manifest"
    metrics = obs.dataset_health(db)
    assert len(metrics) == 1
    assert metrics.iloc[0]["run_id"] == "manifest-demo-run-batch"

    # Idempotent re-import.
    obs.collect_manifest(manifest, db_path=db)
    assert len(obs.run_history(db)) == 1
    assert len(obs.dataset_health(db)) == 1


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def test_cli_status_history_and_detect(db: Path, capsys):
    _seed_history(db, "items", [100, 100, 100])
    run = _current(db, "items", 10)
    assert obs_cli.main(["--database", str(db), "status"]) == 0
    assert "runs" in capsys.readouterr().out

    assert obs_cli.main(["--database", str(db), "--json", "history", "--limit", "5"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert isinstance(payload, list) and payload

    assert obs_cli.main(["--database", str(db), "anomalies"]) == 0
    capsys.readouterr()

    code = obs_cli.main(["--database", str(db), "detect", "--run-id", run,
                         "--fail-on", "critical"])
    assert code == 2
    code = obs_cli.main(["--database", str(db), "detect", "--run-id", run,
                         "--fail-on", "never"])
    assert code == 0


def test_cli_refresh_health_and_prune(db: Path, capsys):
    base = _now() - timedelta(days=800)
    obs.record_source_event("old-run", "demo", "success", db_path=db,
                            started_at=base, finished_at=base + timedelta(minutes=1),
                            rows_written=5)
    assert obs_cli.main(["--database", str(db), "refresh-health"]) == 0
    capsys.readouterr()
    assert obs_cli.main(["--database", str(db), "prune", "--days", "730"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["source_events"] == 1


def test_cli_reconcile(db: Path, capsys):
    obs.start_run("demo", db_path=db, run_id="stale-run")
    con = duckdb.connect(str(db))
    try:
        con.execute(
            "update observability.pipeline_runs "
            "set started_at = now() - interval 10 hour where run_id = 'stale-run'"
        )
    finally:
        con.close()
    assert obs_cli.main(["--database", str(db), "reconcile", "--hours", "6"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["runs_reconciled"] == 1
