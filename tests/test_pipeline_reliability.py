"""End-to-end reliability tests for the pipeline CLI.

Failure scenarios are injected with fake adapters, so no network is used and no
real source is affected. Each test asserts the execution contract: exit code,
run status, source events, dataset metrics and recovery.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import duckdb
import pandas as pd
import pytest

from tech_jobs import observability as obs
from tech_jobs.config import get_settings
from tech_jobs.storage import write_bronze

ROOT = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location("run_pipeline_cli", ROOT / "scripts" / "run_pipeline.py")
pipeline = importlib.util.module_from_spec(_SPEC)
assert _SPEC.loader is not None
_SPEC.loader.exec_module(pipeline)


@pytest.fixture()
def env(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("TECH_JOBS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("DUCKDB_PATH", str(tmp_path / "warehouse.duckdb"))
    get_settings.cache_clear()
    yield tmp_path
    get_settings.cache_clear()


def _db(env: Path) -> Path:
    return env / "warehouse.duckdb"


def _register(monkeypatch, **adapters) -> None:
    merged = dict(pipeline.ADAPTERS)
    merged.update(adapters)
    monkeypatch.setattr(pipeline, "ADAPTERS", merged)


def _adapter(frame: pd.DataFrame, source: str = "fake", dataset: str = "items"):
    def run(force: bool = False):
        del force
        return [
            write_bronze(
                frame, source, dataset, snapshot_date="2026-12-07",
                key_cols=["id"] if "id" in frame.columns else None,
            )
        ]

    return run


def _latest_run(env: Path) -> dict:
    con = duckdb.connect(str(_db(env)), read_only=True)
    try:
        row = con.execute(
            "select * from observability.pipeline_runs order by started_at desc limit 1"
        ).fetchdf().iloc[0]
        return row.to_dict()
    finally:
        con.close()


def _scalar(env: Path, sql: str, params: list | None = None):
    con = duckdb.connect(str(_db(env)), read_only=True)
    try:
        return con.execute(sql, params or []).fetchone()[0]
    finally:
        con.close()


def test_initial_run_records_lifecycle(env, monkeypatch):
    _register(monkeypatch, fake_ok=_adapter(pd.DataFrame({"id": [1, 2, 3], "v": ["a", "b", "c"]})))
    assert pipeline.main(["--source", "fake_ok"]) == 0
    run = _latest_run(env)
    assert run["execution_status"] == "success"
    assert run["sources_attempted"] == 1
    assert run["sources_succeeded"] == 1
    assert run["datasets_written"] == 1
    assert run["rows_written"] == 3
    assert run["completed_at"] is not None
    assert _scalar(env, "select count(*) from observability.source_events") == 1
    assert _scalar(env, "select count(*) from observability.dataset_metrics") == 1


def test_repeated_run_is_stable(env, monkeypatch):
    _register(monkeypatch, fake_ok=_adapter(pd.DataFrame({"id": [1, 2, 3], "v": ["a", "b", "c"]})))
    assert pipeline.main(["--source", "fake_ok"]) == 0
    assert pipeline.main(["--source", "fake_ok"]) == 0
    latest = pd.read_parquet(env / "data" / "bronze" / "fake" / "items" / "latest" / "part-000.parquet")
    assert len(latest) == 3
    assert _scalar(env, "select count(*) from observability.pipeline_runs") == 2
    # Every run is independently traceable.
    assert _scalar(env, "select count(distinct run_id) from observability.dataset_metrics") == 2


def test_partial_failure_continues_and_is_recorded(env, monkeypatch):
    def fail(force: bool = False):
        del force
        raise RuntimeError("simulated source failure")

    _register(
        monkeypatch,
        fake_fail=fail,
        fake_ok=_adapter(pd.DataFrame({"id": [1, 2], "v": ["a", "b"]})),
    )
    code = pipeline.main(["--source", "fake_fail,fake_ok", "--continue-on-error"])
    assert code == 1
    run = _latest_run(env)
    assert run["execution_status"] == "failed"
    assert run["sources_attempted"] == 2
    assert run["sources_succeeded"] == 1
    assert run["sources_failed"] == 1
    assert run["error_type"] == "RuntimeError"
    assert _scalar(env, "select count(*) from observability.source_events") == 2
    assert _scalar(
        env, "select count(*) from observability.source_events where status = 'failed'"
    ) == 1
    # The successful source still wrote its dataset.
    assert _scalar(env, "select count(*) from observability.dataset_metrics") == 1


def test_recovery_after_failure(env, monkeypatch):
    state = {"fail": True}

    def flaky(force: bool = False):
        del force
        if state["fail"]:
            raise RuntimeError("transient")
        return [write_bronze(pd.DataFrame({"id": [1], "v": ["a"]}), "fake", "items",
                             snapshot_date="2026-12-07", key_cols=["id"])]

    _register(monkeypatch, fake_flaky=flaky)
    assert pipeline.main(["--source", "fake_flaky"]) == 1
    assert _scalar(env, "select consecutive_failures from observability.source_health where source_name='fake_flaky'") == 1
    state["fail"] = False
    assert pipeline.main(["--source", "fake_flaky"]) == 0
    # Refresh explicitly so the assertion does not depend on sub-second event
    # ordering; the failed-run assertion above already exercises the automatic
    # refresh performed at run close.
    obs.refresh_source_health(_db(env))
    con = duckdb.connect(str(_db(env)), read_only=True)
    try:
        row = con.execute(
            "select last_status, consecutive_failures from observability.source_health "
            "where source_name='fake_flaky'"
        ).fetchone()
    finally:
        con.close()
    assert row == ("success", 0)


def test_missing_source_fails_before_creating_a_run(env):
    with pytest.raises(SystemExit):
        pipeline.main(["--source", "does_not_exist"])
    assert not _db(env).exists()


def test_schema_change_is_detected(env, monkeypatch):
    _register(monkeypatch, fake_schema=_adapter(pd.DataFrame({"id": [1, 2], "v": ["a", "b"]})))
    assert pipeline.main(["--source", "fake_schema"]) == 0
    _register(monkeypatch, fake_schema=_adapter(pd.DataFrame({"id": [3, 4], "w": ["c", "d"]})))
    assert pipeline.main(["--source", "fake_schema"]) == 0
    run_id = _latest_run(env)["run_id"]
    found = obs.detect_anomalies(_db(env), run_id=run_id)
    schema = [a for a in found if a["anomaly_type"] == "schema_change"]
    assert len(schema) == 1
    assert schema[0]["severity"] == "warning"


def test_zero_volume_after_history_is_critical(env, monkeypatch):
    rows = {"n": 100}

    def volume(force: bool = False):
        del force
        frame = pd.DataFrame({"id": range(rows["n"]), "v": ["x"] * rows["n"]})
        return [write_bronze(frame, "fake_vol", "items", snapshot_date="2026-12-07", key_cols=["id"])]

    _register(monkeypatch, fake_vol=volume)
    for _ in range(3):
        assert pipeline.main(["--source", "fake_vol"]) == 0
    rows["n"] = 0
    assert pipeline.main(["--source", "fake_vol"]) == 0
    run_id = _latest_run(env)["run_id"]
    found = obs.detect_anomalies(_db(env), run_id=run_id)
    zero = [a for a in found if a["anomaly_type"] == "zero_records"]
    assert len(zero) == 1
    assert zero[0]["severity"] == "critical"
    assert zero[0]["expected_high"] == 100


def test_stale_runs_are_reconciled(env):
    obs.start_run("demo", db_path=_db(env), run_id="old-run")
    obs.start_run("demo", db_path=_db(env), run_id="new-run")
    con = duckdb.connect(str(_db(env)))
    try:
        con.execute(
            "update observability.pipeline_runs "
            "set started_at = now() - interval 10 hour where run_id = 'old-run'"
        )
    finally:
        con.close()
    assert obs.reconcile_stale_runs(_db(env), older_than_hours=6) == 1
    con = duckdb.connect(str(_db(env)), read_only=True)
    try:
        statuses = dict(con.execute(
            "select run_id, execution_status from observability.pipeline_runs"
        ).fetchall())
    finally:
        con.close()
    assert statuses == {"old-run": "failed", "new-run": "running"}
    assert obs.reconcile_stale_runs(_db(env), older_than_hours=6) == 0
