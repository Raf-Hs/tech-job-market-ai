"""Lightweight data observability for the pipeline.

Stores execution metadata, dataset metrics, dbt quality results and detected
anomalies in a dedicated ``observability`` schema of the DuckDB warehouse. The
schema is independent of the dbt-managed schemas, so a warehouse rebuild does
not erase history.

Design principles
-----------------
- Idempotent registration: every table has a natural primary key and writes use
  ``insert or replace``, so re-collecting the same artifacts does not duplicate.
- Explainable anomalies: fixed statistical rules (absolute thresholds,
  percentage change vs a rolling median, staleness, schema change, quality
  failures) with the observed value and the expected range recorded.
- No external monitoring service and no machine learning on a handful of runs.
- History lives in the local warehouse file (gitignored). It is reproducible
  from the ingestion manifest and dbt artifacts with ``scripts/obs.py``.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import uuid
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import duckdb

from tech_jobs.config import get_settings
from tech_jobs.logging_utils import get_logger

LOG = get_logger(__name__)
SCHEMA = "observability"

DEFAULT_THRESHOLDS: dict[str, float | int] = {
    "volume_warn_pct": 0.50,
    "volume_critical_pct": 0.80,
    "min_history_runs": 3,
    "min_median_records": 20,
    "stale_warn_hours": 48,
    "stale_critical_hours": 168,
    "duplicate_rate_warn": 0.05,
    "duplicate_rate_critical": 0.20,
    "null_rate_warn": 0.30,
    "active_anomaly_days": 14,
    "retention_days": 730,
}

DDL = [
    f"""
    create table if not exists {SCHEMA}.pipeline_runs (
        run_id varchar primary key,
        pipeline_name varchar not null,
        execution_status varchar not null,
        started_at timestamp not null,
        completed_at timestamp,
        duration_seconds double,
        execution_environment varchar,
        git_commit varchar,
        host varchar,
        sources_attempted bigint default 0,
        sources_succeeded bigint default 0,
        sources_failed bigint default 0,
        datasets_written bigint default 0,
        rows_written bigint default 0,
        error_type varchar,
        error_message varchar,
        metadata_json varchar,
        recorded_at timestamp not null
    )
    """,
    f"""
    create table if not exists {SCHEMA}.source_events (
        run_id varchar not null,
        source_name varchar not null,
        started_at timestamp,
        finished_at timestamp,
        duration_seconds double,
        status varchar not null,
        rows_written bigint,
        dataset_count bigint,
        error_type varchar,
        error_message varchar,
        recorded_at timestamp not null,
        primary key (run_id, source_name)
    )
    """,
    f"""
    create table if not exists {SCHEMA}.dataset_metrics (
        run_id varchar not null,
        source_name varchar not null,
        dataset_name varchar not null,
        batch_id varchar not null,
        written_at timestamp,
        recorded_at timestamp not null,
        records_read bigint,
        records_written bigint,
        records_rejected bigint,
        duplicate_count bigint,
        null_count bigint,
        column_count bigint,
        schema_hash varchar,
        schema_version varchar,
        data_freshness_hours double,
        processing_duration_seconds double,
        snapshot_date varchar,
        source_url varchar,
        primary key (run_id, source_name, dataset_name, batch_id)
    )
    """,
    f"""
    create table if not exists {SCHEMA}.quality_results (
        run_id varchar not null,
        test_unique_id varchar not null,
        dataset_name varchar,
        check_name varchar,
        status varchar not null,
        severity varchar,
        failures bigint,
        execution_time_seconds double,
        message varchar,
        recorded_at timestamp not null,
        primary key (run_id, test_unique_id)
    )
    """,
    f"""
    create table if not exists {SCHEMA}.anomalies (
        anomaly_id varchar primary key,
        run_id varchar,
        detected_at timestamp not null,
        source_name varchar,
        dataset_name varchar,
        anomaly_type varchar not null,
        severity varchar not null,
        observed_value double,
        expected_low double,
        expected_high double,
        message varchar not null,
        details_json varchar
    )
    """,
    f"""
    create table if not exists {SCHEMA}.source_health (
        source_name varchar primary key,
        last_attempt_at timestamp,
        last_success_at timestamp,
        last_status varchar,
        consecutive_failures bigint,
        runs_observed bigint,
        rows_last_run bigint,
        rows_median_last5 double,
        volume_change_pct double,
        refreshed_at timestamp
    )
    """,
]

VIEWS = [
    f"""
    create or replace view {SCHEMA}.quality_by_run as
    select
        run_id,
        count(*) as checks,
        sum(case when status = 'pass' then 1 else 0 end) as passed,
        sum(case when status = 'warn' then 1 else 0 end) as warnings,
        sum(case when status in ('fail', 'error') then 1 else 0 end) as failed,
        round(avg(execution_time_seconds), 3) as avg_execution_seconds,
        max(recorded_at) as last_recorded_at
    from {SCHEMA}.quality_results
    group by 1
    """,
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def utc_now() -> datetime:
    # Microseconds are kept so events from the same second (for example a
    # failed run immediately followed by a successful retry) order correctly.
    return datetime.now(UTC).replace(tzinfo=None)


def parse_timestamp(value: Any) -> datetime | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        parsed = value
    else:
        try:
            parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except ValueError:
            return None
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(UTC).replace(tzinfo=None)
    return parsed.replace(microsecond=0)


def thresholds(overrides: dict | None = None) -> dict[str, float | int]:
    merged = dict(DEFAULT_THRESHOLDS)
    merged.update(get_settings().observability or {})
    # Explicit call-site overrides win over configuration (useful for
    # sensitivity runs and tests).
    merged.update(overrides or {})
    return merged


def git_commit() -> str | None:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=get_settings().project_root,
            stderr=subprocess.DEVNULL, text=True,
        ).strip()[:12]
    except (OSError, subprocess.CalledProcessError):
        return None


def connect(db_path: Path | str | None = None, read_only: bool = False) -> duckdb.DuckDBPyConnection:
    path = Path(db_path) if db_path else get_settings().warehouse
    if not read_only:
        path.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(path), read_only=read_only)


def ensure_schema(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(f"create schema if not exists {SCHEMA}")
    for statement in DDL:
        con.execute(statement)
    for statement in VIEWS:
        con.execute(statement)


def has_schema(con: duckdb.DuckDBPyConnection) -> bool:
    return bool(con.execute(
        "select count(*) from information_schema.schemata where schema_name = ?", [SCHEMA]
    ).fetchone()[0])


def _json(payload: dict | None) -> str | None:
    return json.dumps(payload, default=str) if payload else None


def _anomaly_id(run_id: str | None, dataset: str | None, anomaly_type: str) -> str:
    payload = f"{run_id or 'latest'}|{dataset or 'pipeline'}|{anomaly_type}"
    return hashlib.md5(payload.encode("utf-8")).hexdigest()[:16]


def _num(value: Any) -> float | None:
    """Return a float for real numbers, None for None/NaN/unparseable."""
    if value is None:
        return None
    try:
        if value != value:  # NaN
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _anomaly(
    run: str | None,
    dataset: str | None,
    source: str | None,
    kind: str,
    severity: str,
    message: str,
    observed: float | None,
    low: float | None,
    high: float | None,
    details: dict | None = None,
    key_extra: str | None = None,
) -> dict:
    return {
        "anomaly_id": _anomaly_id(
            run, f"{dataset}|{key_extra}" if key_extra else dataset, kind
        ),
        "run_id": run,
        "detected_at": utc_now(),
        "source_name": source,
        "dataset_name": dataset,
        "anomaly_type": kind,
        "severity": severity,
        "observed_value": observed,
        "expected_low": low,
        "expected_high": high,
        "message": message,
        "details_json": _json(details),
    }


# ---------------------------------------------------------------------------
# Pipeline run registry
# ---------------------------------------------------------------------------


def start_run(
    pipeline_name: str,
    db_path: Path | str | None = None,
    environment: str | None = None,
    metadata: dict | None = None,
    run_id: str | None = None,
) -> str:
    """Register a run as 'running' and return its id.

    Registration is idempotent on run_id: calling it twice keeps one row. A
    random suffix keeps concurrent invocations distinct.
    """
    run_id = run_id or f"{pipeline_name}-{utc_now():%Y%m%dT%H%M%S}-{uuid.uuid4().hex[:6]}"
    con = connect(db_path)
    try:
        ensure_schema(con)
        con.execute(
            f"""
            insert or replace into {SCHEMA}.pipeline_runs (
                run_id, pipeline_name, execution_status, started_at, completed_at,
                duration_seconds, execution_environment, git_commit, host,
                sources_attempted, sources_succeeded, sources_failed,
                datasets_written, rows_written, error_type, error_message,
                metadata_json, recorded_at
            ) values (?, ?, 'running', ?, null, null, ?, ?, ?, 0, 0, 0, 0, 0, null, null, ?, ?)
            """,
            [
                run_id,
                pipeline_name,
                utc_now(),
                environment or get_settings().env,
                git_commit(),
                os.environ.get("COMPUTERNAME") or os.environ.get("HOSTNAME"),
                _json(metadata),
                utc_now(),
            ],
        )
    finally:
        con.close()
    return run_id


def finish_run(
    run_id: str,
    status: str,
    db_path: Path | str | None = None,
    error: BaseException | None = None,
    sources_attempted: int = 0,
    sources_succeeded: int = 0,
    sources_failed: int = 0,
    datasets_written: int = 0,
    rows_written: int = 0,
) -> None:
    if status not in {"success", "failed", "partial"}:
        raise ValueError(f"Invalid status: {status}")
    con = connect(db_path)
    try:
        ensure_schema(con)
        row = con.execute(
            f"select started_at from {SCHEMA}.pipeline_runs where run_id = ?", [run_id]
        ).fetchone()
        if row is None:
            raise KeyError(f"Unknown run_id: {run_id}")
        completed = utc_now()
        duration = max((completed - row[0]).total_seconds(), 0.0)
        con.execute(
            f"""
            update {SCHEMA}.pipeline_runs set
                execution_status = ?, completed_at = ?, duration_seconds = ?,
                sources_attempted = ?, sources_succeeded = ?, sources_failed = ?,
                datasets_written = ?, rows_written = ?,
                error_type = ?, error_message = ?
            where run_id = ?
            """,
            [
                status, completed, round(duration, 2),
                sources_attempted, sources_succeeded, sources_failed,
                datasets_written, rows_written,
                type(error).__name__ if error else None,
                str(error)[:2000] if error else None,
                run_id,
            ],
        )
    finally:
        con.close()


def record_source_event(
    run_id: str,
    source_name: str,
    status: str,
    db_path: Path | str | None = None,
    started_at: datetime | str | None = None,
    finished_at: datetime | str | None = None,
    rows_written: int | None = None,
    dataset_count: int | None = None,
    error: BaseException | None = None,
) -> None:
    started = parse_timestamp(started_at) or utc_now()
    finished = parse_timestamp(finished_at) or utc_now()
    duration = max((finished - started).total_seconds(), 0.0)
    con = connect(db_path)
    try:
        ensure_schema(con)
        con.execute(
            f"""
            insert or replace into {SCHEMA}.source_events (
                run_id, source_name, started_at, finished_at, duration_seconds,
                status, rows_written, dataset_count, error_type, error_message,
                recorded_at
            ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                run_id, source_name, started, finished, round(duration, 2), status,
                rows_written, dataset_count,
                type(error).__name__ if error else None,
                str(error)[:2000] if error else None,
                utc_now(),
            ],
        )
    finally:
        con.close()


# ---------------------------------------------------------------------------
# Dataset metrics
# ---------------------------------------------------------------------------


def record_dataset_writes(
    run_id: str,
    writes: Iterable[dict],
    db_path: Path | str | None = None,
    processing_seconds: float | None = None,
) -> int:
    """Persist one metric row per dataset write (from WriteResult.as_dict())."""
    con = connect(db_path)
    recorded = utc_now()
    count = 0
    try:
        ensure_schema(con)
        for write in writes:
            written_at = parse_timestamp(write.get("written_at")) or recorded
            freshness = round((recorded - written_at).total_seconds() / 3600.0, 3)
            con.execute(
                f"""
                insert or replace into {SCHEMA}.dataset_metrics (
                    run_id, source_name, dataset_name, batch_id, written_at,
                    recorded_at, records_read, records_written, records_rejected,
                    duplicate_count, null_count, column_count, schema_hash,
                    schema_version, data_freshness_hours,
                    processing_duration_seconds, snapshot_date, source_url
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    run_id,
                    write.get("source"),
                    write.get("dataset"),
                    write.get("batch_id"),
                    written_at,
                    recorded,
                    write.get("rows"),
                    write.get("rows"),
                    write.get("records_rejected"),
                    write.get("duplicate_count"),
                    write.get("null_count"),
                    write.get("column_count"),
                    write.get("schema_hash"),
                    write.get("schema_hash"),
                    freshness,
                    processing_seconds,
                    write.get("snapshot_date"),
                    write.get("source_url"),
                ],
            )
            count += 1
    finally:
        con.close()
    return count


# ---------------------------------------------------------------------------
# Quality history from dbt artifacts
# ---------------------------------------------------------------------------


def collect_dbt_results(
    run_results_path: Path | str,
    manifest_path: Path | str | None = None,
    db_path: Path | str | None = None,
    run_id: str | None = None,
) -> dict:
    """Import dbt test results into the quality history.

    Reuses the tests that already exist in the dbt project instead of
    duplicating validation logic. Returns a summary dict.
    """
    run_results_path = Path(run_results_path)
    if not run_results_path.exists():
        raise FileNotFoundError(f"dbt run_results not found: {run_results_path}")
    run_results = json.loads(run_results_path.read_text(encoding="utf-8"))
    manifest: dict = {}
    manifest_path = Path(manifest_path) if manifest_path else run_results_path.with_name("manifest.json")
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    metadata = run_results.get("metadata", {})
    invocation_id = metadata.get("invocation_id", uuid.uuid4().hex)
    run_id = run_id or f"dbt-{invocation_id[:12]}"
    elapsed = float(run_results.get("elapsed_time", 0) or 0)
    completed = parse_timestamp(metadata.get("generated_at")) or utc_now()
    started = completed - timedelta(seconds=elapsed)

    tests = [r for r in run_results.get("results", []) if r.get("unique_id", "").startswith("test.")]
    failures = 0
    warnings = 0
    con = connect(db_path)
    try:
        ensure_schema(con)
        # Register the dbt invocation itself if the caller did not attach it to
        # an existing pipeline run.
        existing = con.execute(
            f"select count(*) from {SCHEMA}.pipeline_runs where run_id = ?", [run_id]
        ).fetchone()[0]
        owns_run = not existing
        if owns_run:
            con.execute(
                f"""
                insert or replace into {SCHEMA}.pipeline_runs (
                    run_id, pipeline_name, execution_status, started_at, completed_at,
                    duration_seconds, execution_environment, git_commit, host,
                    sources_attempted, sources_succeeded, sources_failed,
                    datasets_written, rows_written, error_type, error_message,
                    metadata_json, recorded_at
                ) values (?, 'dbt_build', 'running', ?, ?, ?, ?, ?, null, 0, 0, 0, 0, 0,
                          null, null, ?, ?)
                """,
                [run_id, started, completed, round(elapsed, 2), get_settings().env,
                 git_commit(), _json({"invocation_id": invocation_id}), utc_now()],
            )
        for result in tests:
            unique_id = result["unique_id"]
            node = manifest.get("nodes", {}).get(unique_id, {})
            status = "pass" if result.get("status") == "success" else result.get("status", "unknown")
            if status in {"fail", "error"}:
                failures += 1
            elif status == "warn":
                warnings += 1
            dataset = None
            attached = node.get("attached_node")
            if attached:
                dataset = attached.split(".")[-1]
            else:
                parents = [d for d in node.get("depends_on", {}).get("nodes", [])
                           if d.startswith("model.")]
                dataset = parents[0].split(".")[-1] if parents else None
            check_name = (
                (node.get("test_metadata") or {}).get("name")
                or node.get("name")
                or unique_id.split(".")[-1]
            )
            con.execute(
                f"""
                insert or replace into {SCHEMA}.quality_results (
                    run_id, test_unique_id, dataset_name, check_name, status,
                    severity, failures, execution_time_seconds, message, recorded_at
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    run_id, unique_id, dataset, check_name, status,
                    node.get("config", {}).get("severity"),
                    result.get("failures"),
                    result.get("execution_time"),
                    (result.get("message") or "")[:2000],
                    utc_now(),
                ],
            )
        if owns_run:
            con.execute(
                f"""
                update {SCHEMA}.pipeline_runs set
                    execution_status = ?, completed_at = ?, duration_seconds = ?
                where run_id = ?
                """,
                [
                    "failed" if failures else "success",
                    completed,
                    round(elapsed, 2),
                    run_id,
                ],
            )
    finally:
        con.close()
    return {
        "run_id": run_id,
        "tests": len(tests),
        "failures": failures,
        "warnings": warnings,
    }


# ---------------------------------------------------------------------------
# Import historical ingestion manifests
# ---------------------------------------------------------------------------


def collect_manifest(
    manifest_path: Path | str,
    db_path: Path | str | None = None,
    bronze_dir: Path | str | None = None,
) -> dict:
    """Import run and write events from the append-only ingestion manifest.

    Historical runs are marked ``execution_environment = 'imported-manifest'``
    so they are never confused with live pipeline runs. Writes are attached to
    the source run whose time window contains them; unmatched writes get their
    own synthetic run. Idempotent on the natural keys.
    """
    manifest_path = Path(manifest_path)
    if not manifest_path.exists():
        raise FileNotFoundError(f"Ingestion manifest not found: {manifest_path}")
    entries: list[dict] = []
    for line in manifest_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:
            continue

    run_events = [e for e in entries if e.get("event") == "run"]
    write_events = [e for e in entries if e.get("event") == "write"]
    windows: dict[str, list[tuple[datetime, datetime, str]]] = {}
    for event in run_events:
        start = parse_timestamp(event.get("started_at"))
        end = parse_timestamp(event.get("finished_at"))
        if start and end:
            windows.setdefault(event.get("source", ""), []).append(
                (start, end, f"manifest-{event.get('source')}-{event.get('batch_id')}")
            )

    con = connect(db_path)
    imported_runs = 0
    imported_writes = 0
    try:
        ensure_schema(con)
        for event in run_events:
            run_id = f"manifest-{event.get('source')}-{event.get('batch_id')}"
            start = parse_timestamp(event.get("started_at")) or utc_now()
            end = parse_timestamp(event.get("finished_at")) or start
            status = "success" if event.get("status") == "success" else "failed"
            con.execute(
                f"""
                insert or replace into {SCHEMA}.pipeline_runs (
                    run_id, pipeline_name, execution_status, started_at, completed_at,
                    duration_seconds, execution_environment, git_commit, host,
                    sources_attempted, sources_succeeded, sources_failed,
                    datasets_written, rows_written, error_type, error_message,
                    metadata_json, recorded_at
                ) values (?, 'ingestion_import', ?, ?, ?, ?, 'imported-manifest', null, null,
                          1, ?, ?, 0, ?, null, ?, null, ?)
                """,
                [
                    run_id, status, start, end,
                    round((end - start).total_seconds(), 2),
                    1 if status == "success" else 0,
                    1 if status != "success" else 0,
                    event.get("rows") or 0,
                    event.get("error"),
                    utc_now(),
                ],
            )
            con.execute(
                f"""
                insert or replace into {SCHEMA}.source_events (
                    run_id, source_name, started_at, finished_at, duration_seconds,
                    status, rows_written, dataset_count, error_type, error_message,
                    recorded_at
                ) values (?, ?, ?, ?, ?, ?, ?, ?, null, ?, ?)
                """,
                [
                    run_id, event.get("source"), start, end,
                    round((end - start).total_seconds(), 2), status,
                    event.get("rows"), len(event.get("datasets") or []),
                    event.get("error"), utc_now(),
                ],
            )
            imported_runs += 1

        for event in write_events:
            written_at = parse_timestamp(event.get("written_at")) or utc_now()
            run_id = None
            for start, end, candidate in windows.get(event.get("source", ""), []):
                if start - timedelta(seconds=5) <= written_at <= end + timedelta(seconds=5):
                    run_id = candidate
                    break
            run_id = run_id or f"manifest-write-{event.get('batch_id')}"
            con.execute(
                f"""
                insert or replace into {SCHEMA}.dataset_metrics (
                    run_id, source_name, dataset_name, batch_id, written_at,
                    recorded_at, records_read, records_written, records_rejected,
                    duplicate_count, null_count, column_count, schema_hash,
                    schema_version, data_freshness_hours,
                    processing_duration_seconds, snapshot_date, source_url
                ) values (?, ?, ?, ?, ?, ?, ?, ?, null, ?, ?, ?, ?, ?, ?, null, ?, ?)
                """,
                [
                    run_id, event.get("source"), event.get("dataset"),
                    event.get("batch_id"), written_at, written_at,
                    event.get("rows"), event.get("rows"),
                    event.get("duplicate_count"), event.get("null_count"),
                    event.get("column_count"),
                    event.get("schema_hash"),
                    event.get("schema_hash"),
                    round((utc_now() - written_at).total_seconds() / 3600.0, 3),
                    event.get("snapshot_date"), event.get("source_url"),
                ],
            )
            imported_writes += 1
    finally:
        con.close()
    refresh_source_health(db_path)
    return {"runs": imported_runs, "writes": imported_writes}


# ---------------------------------------------------------------------------
# Source health
# ---------------------------------------------------------------------------


def refresh_source_health(db_path: Path | str | None = None) -> int:
    """Recompute one health row per source from the source event history."""
    con = connect(db_path)
    try:
        ensure_schema(con)
        events = con.execute(
            f"""
            select source_name, started_at, status, rows_written
            from {SCHEMA}.source_events
            where started_at is not null
            order by source_name, started_at desc, recorded_at desc
            """
        ).fetchdf()
        refreshed = utc_now()
        rows = []
        for source, group in events.groupby("source_name"):
            group = group.sort_values("started_at", ascending=False)
            consecutive = 0
            for status in group["status"]:
                if status == "success":
                    break
                consecutive += 1
            last = group.iloc[0]
            successes = group[group["status"] == "success"]
            success_rows = successes["rows_written"].dropna()
            recent_rows = success_rows.head(5)
            median_rows = float(recent_rows.median()) if not recent_rows.empty else None
            last_rows = float(success_rows.iloc[0]) if not success_rows.empty else None
            change = None
            if last_rows is not None and median_rows:
                change = round(last_rows / median_rows - 1, 4)
            rows.append([
                source, last["started_at"],
                successes["started_at"].max() if not successes.empty else None,
                last["status"], consecutive, len(group), last_rows, median_rows, change, refreshed,
            ])
        con.execute(f"delete from {SCHEMA}.source_health")
        if rows:
            con.executemany(
                f"""
                insert into {SCHEMA}.source_health (
                    source_name, last_attempt_at, last_success_at, last_status,
                    consecutive_failures, runs_observed, rows_last_run,
                    rows_median_last5, volume_change_pct, refreshed_at
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )
        return len(rows)
    finally:
        con.close()


# ---------------------------------------------------------------------------
# Anomaly detection
# ---------------------------------------------------------------------------


def _severity(value: float, warn: float, critical: float) -> str | None:
    if value >= critical:
        return "critical"
    if value >= warn:
        return "warning"
    return None


def detect_anomalies(
    db_path: Path | str | None = None,
    run_id: str | None = None,
    overrides: dict | None = None,
) -> list[dict]:
    """Detect explainable anomalies for a run (or the latest metrics).

    Rules:
      * zero records after a history of real volume;
      * record volume change vs the historical median beyond thresholds;
      * stale dataset (freshness hours);
      * schema hash change vs the previous run;
      * duplicate-rate and null-rate thresholds;
      * failed or warned dbt quality checks.

    Anomalies for the target run are replaced, so repeated detection is
    idempotent. Returns the anomaly rows written.
    """
    cfg = thresholds(overrides)
    con = connect(db_path)
    found: list[dict] = []
    try:
        ensure_schema(con)
        if run_id:
            target_runs = [run_id]
        else:
            target_runs = [r[0] for r in con.execute(
                f"select distinct run_id from {SCHEMA}.dataset_metrics"
            ).fetchall()]
        for target in target_runs:
            metrics = con.execute(
                f"""
                select * from {SCHEMA}.dataset_metrics
                where run_id = ?
                qualify row_number() over (partition by source_name, dataset_name order by recorded_at desc) = 1
                """,
                [target],
            ).fetchdf()
            for _, metric in metrics.iterrows():
                history = con.execute(
                    f"""
                    select records_written, schema_hash, recorded_at from {SCHEMA}.dataset_metrics
                    where dataset_name = ? and source_name = ? and run_id <> ?
                      and records_written is not null
                    order by recorded_at
                    """,
                    [metric["dataset_name"], metric["source_name"], target],
                ).fetchdf()
                history = history.dropna(subset=["records_written"])
                rows = history["records_written"].astype(float).tolist()
                median = float(history["records_written"].median()) if rows else None
                enough = len(rows) >= int(cfg["min_history_runs"]) and (median or 0) >= float(cfg["min_median_records"])
                current_f = _num(metric["records_written"])

                def add(kind: str, severity: str, message: str, observed, low, high,
                        details=None, _target=target, _dataset=metric["dataset_name"],
                        _source=metric["source_name"]):
                    found.append(_anomaly(
                        _target, _dataset, _source, kind, severity, message,
                        observed, low, high, details,
                    ))

                if enough and current_f is not None:
                    if current_f == 0:
                        add(
                            "zero_records", "critical",
                            f"{metric['source_name']}/{metric['dataset_name']} returned 0 records; "
                            f"expected around {median:.0f} based on {len(rows)} historical runs.",
                            0.0, max(median * (1 - float(cfg["volume_critical_pct"])), 0), median,
                        )
                    else:
                        change = abs(current_f - median) / median if median else 0
                        severity = _severity(change, float(cfg["volume_warn_pct"]), float(cfg["volume_critical_pct"]))
                        if severity:
                            low = round(median * (1 - float(cfg["volume_critical_pct"])), 1)
                            high = round(median * (1 + float(cfg["volume_critical_pct"])), 1)
                            direction = "spike" if current_f > median else "drop"
                            add(
                                f"volume_{direction}", severity,
                                f"{metric['source_name']}/{metric['dataset_name']} record volume "
                                f"{direction} of {change:.0%} ({median:.0f} -> {current_f:.0f}); "
                                f"expected between {low:.0f} and {high:.0f} based on the historical median.",
                                current_f, low, high,
                            )

                written_at = parse_timestamp(metric["written_at"])
                freshness = (
                    round((utc_now() - written_at).total_seconds() / 3600.0, 2)
                    if written_at else None
                )
                if freshness is not None:
                    severity = _severity(freshness, float(cfg["stale_warn_hours"]), float(cfg["stale_critical_hours"]))
                    if severity:
                        add(
                            "stale_dataset", severity,
                            f"{metric['source_name']}/{metric['dataset_name']} is {freshness:.1f}h old; "
                            f"warning at {cfg['stale_warn_hours']}h, critical at {cfg['stale_critical_hours']}h.",
                            freshness, 0.0, float(cfg["stale_warn_hours"]),
                        )

                if metric["schema_hash"] and not history.empty:
                    previous = history["schema_hash"].dropna()
                    if not previous.empty and previous.iloc[-1] != metric["schema_hash"]:
                        add(
                            "schema_change", "warning",
                            f"{metric['source_name']}/{metric['dataset_name']} schema hash changed "
                            f"from {previous.iloc[-1]} to {metric['schema_hash']}.",
                            None, None, None,
                            {"previous": previous.iloc[-1], "current": metric["schema_hash"]},
                        )

                if current_f:
                    duplicate = _num(metric["duplicate_count"])
                    if duplicate is not None:
                        rate = duplicate / current_f
                        severity = _severity(rate, float(cfg["duplicate_rate_warn"]), float(cfg["duplicate_rate_critical"]))
                        if severity:
                            add(
                                "duplicate_rate", severity,
                                f"{metric['source_name']}/{metric['dataset_name']} duplicate rate "
                                f"{rate:.1%} exceeds the threshold.",
                                rate, 0.0, float(cfg["duplicate_rate_warn"]),
                            )
                    null_count = _num(metric["null_count"])
                    column_count = _num(metric["column_count"])
                    if null_count is not None and column_count:
                        rate = null_count / (current_f * column_count)
                        if rate >= float(cfg["null_rate_warn"]):
                            add(
                                "null_rate", "warning",
                                f"{metric['source_name']}/{metric['dataset_name']} null rate "
                                f"{rate:.1%} of cells exceeds {cfg['null_rate_warn']:.0%}.",
                                rate, 0.0, float(cfg["null_rate_warn"]),
                            )

            quality_run_id = run_id
            if not quality_run_id:
                latest = con.execute(
                    f"select run_id from {SCHEMA}.quality_results order by recorded_at desc limit 1"
                ).fetchone()
                quality_run_id = latest[0] if latest else None
            quality = (
                con.execute(
                    f"select * from {SCHEMA}.quality_results where run_id = ?", [quality_run_id]
                ).fetchdf()
                if quality_run_id else con.execute("select 1 where false").fetchdf()
            )
            for _, check in quality.iterrows():
                if check["status"] in {"pass", "skipped"}:
                    continue
                severity = "critical" if check["status"] in {"fail", "error"} else "warning"
                found.append(_anomaly(
                    quality_run_id, check["dataset_name"], None, "quality_check",
                    severity,
                    f"dbt check {check['check_name']} on {check['dataset_name'] or 'unknown'} "
                    f"returned {check['status']} ({check['failures'] or 0} failing rows).",
                    None, 0.0, 0.0,
                    {"test_unique_id": check["test_unique_id"], "message": check["message"]},
                    key_extra=check["test_unique_id"],
                ))

        # Idempotent replacement: for each evaluated run, keep only the
        # anomalies that the current detection produced.
        evaluated_runs = set(target_runs)
        if not run_id:
            latest = con.execute(
                f"select run_id from {SCHEMA}.quality_results order by recorded_at desc limit 1"
            ).fetchone()
            if latest:
                evaluated_runs.add(latest[0])
        for target in sorted(evaluated_runs):
            current_ids = [a["anomaly_id"] for a in found if a["run_id"] == target]
            if current_ids:
                placeholders = ", ".join("?" for _ in current_ids)
                con.execute(
                    f"delete from {SCHEMA}.anomalies where run_id = ? and anomaly_id not in ({placeholders})",
                    [target, *current_ids],
                )
            else:
                con.execute(f"delete from {SCHEMA}.anomalies where run_id = ?", [target])
        for anomaly in found:
            con.execute(
                f"""
                insert or replace into {SCHEMA}.anomalies (
                    anomaly_id, run_id, detected_at, source_name, dataset_name,
                    anomaly_type, severity, observed_value, expected_low,
                    expected_high, message, details_json
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    anomaly["anomaly_id"], anomaly["run_id"], anomaly["detected_at"],
                    anomaly["source_name"], anomaly["dataset_name"],
                    anomaly["anomaly_type"], anomaly["severity"],
                    anomaly["observed_value"], anomaly["expected_low"],
                    anomaly["expected_high"], anomaly["message"], anomaly["details_json"],
                ],
            )
    finally:
        con.close()
    return found


# ---------------------------------------------------------------------------
# Queries (used by the CLI and dashboard)
# ---------------------------------------------------------------------------


def summary(db_path: Path | str | None = None, active_days: int | None = None) -> dict:
    cfg = thresholds()
    days = active_days or int(cfg["active_anomaly_days"])
    con = connect(db_path, read_only=True)
    try:
        if not has_schema(con):
            return {"runs": 0, "successes": 0, "failures": 0, "success_rate": None,
                    "last_run_at": None, "critical_anomalies": 0, "warning_anomalies": 0,
                    "stale_datasets": 0, "sources_with_failures": 0, "quality_checks": 0,
                    "quality_failed": 0}
        runs = con.execute(
            f"select count(*), sum(case when execution_status = 'success' then 1 else 0 end), "
            f"sum(case when execution_status = 'failed' then 1 else 0 end), max(started_at) "
            f"from {SCHEMA}.pipeline_runs"
        ).fetchone()
        anomalies = con.execute(
            f"select severity, count(*) from {SCHEMA}.anomalies "
            f"where detected_at >= now() - interval {int(days)} day group by 1"
        ).fetchall()
        anomaly_counts = dict(anomalies)
        stale = con.execute(
            f"""
            select count(*) from (
                select dataset_name, max(written_at) as last_written
                from {SCHEMA}.dataset_metrics group by 1
            )
            where last_written is null
               or date_diff('hour', last_written, now()) >= ?
            """,
            [int(cfg["stale_warn_hours"])],
        ).fetchone()[0]
        source_failures = con.execute(
            f"select count(*) from {SCHEMA}.source_health where consecutive_failures > 0"
        ).fetchone()[0]
        quality = con.execute(
            f"select count(*), sum(case when status in ('fail', 'error') then 1 else 0 end) "
            f"from {SCHEMA}.quality_results"
        ).fetchone()
        total = runs[0] or 0
        successes = runs[1] or 0
        return {
            "runs": total,
            "successes": successes,
            "failures": runs[2] or 0,
            "success_rate": round(successes / total, 4) if total else None,
            "last_run_at": runs[3],
            "critical_anomalies": anomaly_counts.get("critical", 0),
            "warning_anomalies": anomaly_counts.get("warning", 0),
            "stale_datasets": stale,
            "sources_with_failures": source_failures,
            "quality_checks": quality[0] or 0,
            "quality_failed": quality[1] or 0,
        }
    finally:
        con.close()


def run_history(db_path: Path | str | None = None, limit: int = 20):
    con = connect(db_path, read_only=True)
    try:
        if not has_schema(con):
            return con.execute("select 1 where false").fetchdf()
        return con.execute(
            f"""
            select run_id, pipeline_name, execution_status, started_at, completed_at,
                   duration_seconds, execution_environment, git_commit,
                   sources_attempted, sources_succeeded, sources_failed,
                   datasets_written, rows_written, error_type, error_message
            from {SCHEMA}.pipeline_runs
            order by started_at desc limit ?
            """,
            [limit],
        ).fetchdf()
    finally:
        con.close()


def dataset_health(db_path: Path | str | None = None):
    con = connect(db_path, read_only=True)
    try:
        if not has_schema(con):
            return con.execute("select 1 where false").fetchdf()
        return con.execute(
            f"""
            with latest as (
                select *,
                       row_number() over (partition by source_name, dataset_name order by recorded_at desc) as rn
                from {SCHEMA}.dataset_metrics
            ),
            history as (
                select source_name, dataset_name,
                       median(records_written) as median_records,
                       count(*) as runs,
                       max(records_written) as max_records
                from {SCHEMA}.dataset_metrics
                where records_written is not null
                group by 1, 2
            )
            select
                l.source_name,
                l.dataset_name,
                l.run_id,
                l.records_written,
                l.duplicate_count,
                l.null_count,
                l.column_count,
                l.schema_hash,
                l.written_at,
                round(date_diff('second', l.written_at, now()) / 3600.0, 2) as freshness_hours,
                h.median_records,
                h.runs,
                case when h.median_records > 0
                    then round(l.records_written / h.median_records - 1, 4) end as volume_change_pct,
                case when h.median_records > 0 and l.records_written = 0 then true else false end as is_empty
            from latest l
            left join history h using (source_name, dataset_name)
            where l.rn = 1
            order by l.source_name, l.dataset_name
            """
        ).fetchdf()
    finally:
        con.close()


def source_health(db_path: Path | str | None = None):
    con = connect(db_path, read_only=True)
    try:
        if not has_schema(con):
            return con.execute("select 1 where false").fetchdf()
        return con.execute(f"select * from {SCHEMA}.source_health order by consecutive_failures desc, source_name").fetchdf()
    finally:
        con.close()


def quality_history(db_path: Path | str | None = None, limit: int = 50):
    con = connect(db_path, read_only=True)
    try:
        if not has_schema(con):
            return con.execute("select 1 where false").fetchdf()
        return con.execute(
            f"""
            select * from {SCHEMA}.quality_by_run
            order by run_id desc limit ?
            """,
            [limit],
        ).fetchdf()
    finally:
        con.close()


def active_anomalies(
    db_path: Path | str | None = None,
    days: int | None = None,
    severity: str | None = None,
):
    cfg = thresholds()
    window = int(days or cfg["active_anomaly_days"])
    con = connect(db_path, read_only=True)
    try:
        if not has_schema(con):
            return con.execute("select 1 where false").fetchdf()
        sql = f"""
            select anomaly_id, run_id, detected_at, source_name, dataset_name,
                   anomaly_type, severity, observed_value, expected_low,
                   expected_high, message
            from {SCHEMA}.anomalies
            where detected_at >= now() - interval {window} day
        """
        params: list = []
        if severity:
            sql += " and severity = ?"
            params.append(severity)
        sql += " order by case severity when 'critical' then 1 when 'warning' then 2 else 3 end, detected_at desc"
        return con.execute(sql, params).fetchdf()
    finally:
        con.close()


def prune(db_path: Path | str | None = None, days: int | None = None) -> dict:
    """Delete observability history older than the retention window.

    Child tables are pruned before runs so no metric is orphaned by the
    deletion. Returns the number of rows removed per table.
    """
    cfg = thresholds()
    keep_days = int(days or cfg["retention_days"])
    cutoff = utc_now() - timedelta(days=keep_days)
    con = connect(db_path)
    removed: dict[str, int] = {}
    try:
        ensure_schema(con)
        for table, column in (
            ("anomalies", "detected_at"),
            ("quality_results", "recorded_at"),
            ("dataset_metrics", "recorded_at"),
            ("source_events", "started_at"),
            ("pipeline_runs", "started_at"),
        ):
            count = con.execute(
                f"select count(*) from {SCHEMA}.{table} where {column} < ?", [cutoff]
            ).fetchone()[0]
            if count:
                con.execute(f"delete from {SCHEMA}.{table} where {column} < ?", [cutoff])
            removed[table] = count
        if removed["source_events"] or removed["pipeline_runs"]:
            refresh_source_health(db_path)
    finally:
        con.close()
    return removed


def reconcile_stale_runs(
    db_path: Path | str | None = None, older_than_hours: float = 6
) -> int:
    """Mark runs stuck in 'running' past a threshold as failed.

    A killed process leaves a run open forever. Reconciliation is idempotent and
    is called at the start of every pipeline run, so the next execution cleans
    up an abandoned one. Recent runs are never touched.
    """
    con = connect(db_path)
    try:
        ensure_schema(con)
        cutoff = utc_now() - timedelta(hours=older_than_hours)
        stale = con.execute(
            f"""
            select run_id from {SCHEMA}.pipeline_runs
            where execution_status = 'running' and started_at < ?
            """,
            [cutoff],
        ).fetchall()
        if stale:
            con.execute(
                f"""
                update {SCHEMA}.pipeline_runs set
                    execution_status = 'failed',
                    error_type = 'AbandonedRun',
                    error_message = ?
                where execution_status = 'running' and started_at < ?
                """,
                [
                    "Run was still 'running' after the reconciliation threshold; "
                    "marked failed by reconcile_stale_runs.",
                    cutoff,
                ],
            )
        return len(stale)
    finally:
        con.close()
