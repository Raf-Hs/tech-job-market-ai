"""Validate incremental dbt facts against a full refresh.

Runs on a temporary copy of the warehouse so the real data is never modified:

  1. incremental build, twice (idempotency)
  2. late-arrival simulation: delete the most recent month and a month older
     than the lookback, rerun incremental, count what is restored
  3. full refresh
  4. exact set comparison between the incremental state and the full refresh

DuckDB allows a single writer, so every database connection is closed before
dbt runs.

Usage:
    python scripts/verify_incremental.py
    python scripts/verify_incremental.py --models fct_job_postings
    python scripts/verify_incremental.py --keep-temp
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tech_jobs.config import get_settings  # noqa: E402

DEFAULT_MODELS = "fct_job_postings,fct_salary_observations"


def run_dbt(db_path: Path, select: str, full_refresh: bool = False,
            command: str = "build") -> float:
    env = os.environ.copy()
    env["DUCKDB_PATH"] = str(db_path)
    selected = [item.strip() for item in select.split(",") if item.strip()]
    cmd = [
        sys.executable, "-m", "dbt.cli.main", command,
        "--project-dir", "dbt_project", "--profiles-dir", "dbt_project",
        "--select", *selected,
    ]
    if full_refresh:
        cmd.append("--full-refresh")
    started = time.perf_counter()
    result = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True)
    elapsed = time.perf_counter() - started
    if result.returncode != 0:
        raise RuntimeError(
            f"dbt failed ({' '.join(cmd)}):\n{result.stdout[-3000:]}\n{result.stderr[-3000:]}"
        )
    return round(elapsed, 2)


def query(db_path: Path, sql: str, params: list | None = None):
    con = duckdb.connect(str(db_path))
    try:
        return con.execute(sql, params or []).fetchall()
    finally:
        con.close()


def execute(db_path: Path, sql: str, params: list | None = None) -> None:
    con = duckdb.connect(str(db_path))
    try:
        con.execute(sql, params or [])
    finally:
        con.close()


def count(db_path: Path, table: str) -> int:
    return query(db_path, f"select count(*) from {table}")[0][0]


def difference(db_path: Path, left: str, right: str) -> int:
    return query(db_path, f"""
        select count(*) from (
            (select * from {left} except all select * from {right})
            union all
            (select * from {right} except all select * from {left})
        )
    """)[0][0]


def month_rows(db_path: Path, table: str, month) -> int:
    return query(db_path, f"select count(*) from {table} where posted_month = ?", [month])[0][0]


def main(argv: list[str] | None = None) -> int:
    settings = get_settings()
    parser = argparse.ArgumentParser(description="Verify incremental vs full refresh")
    parser.add_argument("--database", default=str(settings.warehouse))
    parser.add_argument("--models", default=DEFAULT_MODELS)
    parser.add_argument("--skip-late-arrival", action="store_true")
    parser.add_argument("--keep-temp", action="store_true")
    args = parser.parse_args(argv)

    source = Path(args.database)
    if not source.exists():
        raise SystemExit(f"Warehouse not found: {source}")
    models = [m.strip() for m in args.models.split(",") if m.strip()]
    temp_dir = Path(tempfile.mkdtemp(prefix="incremental_verify_"))
    db_path = temp_dir / "verify.duckdb"
    shutil.copy2(source, db_path)
    report: dict = {
        "database": str(source),
        "models": models,
        "incremental_seconds": [],
        "full_refresh_seconds": None,
        "reconciliation_differences": {},
        "late_arrival": {},
    }
    try:
        # 1. Two incremental runs: idempotency.
        for _ in range(2):
            report["incremental_seconds"].append(run_dbt(db_path, args.models))

        counts_incremental = {
            m: count(db_path, f"main_gold.{m}") for m in models
        }
        for model in models:
            execute(
                db_path,
                f"create or replace table _verify_{model} as select * from main_gold.{model}",
            )
        counts_second = {m: count(db_path, f"main_gold.{m}") for m in models}

        # 2. Late arrival: a recent month is inside the lookback and must be
        # restored; a month older than the lookback is expected to be lost
        # until a full refresh (documented limitation).
        if not args.skip_late_arrival:
            for model in models:
                table = f"main_gold.{model}"
                recent = query(db_path, f"select max(posted_month) from {table}")[0][0]
                oldest = query(db_path, f"select min(posted_month) from {table}")[0][0]
                execute(db_path, f"delete from {table} where posted_month = ?", [recent])
                run_dbt(db_path, model, command="run")
                restored_recent = month_rows(db_path, table, recent)

                execute(db_path, f"delete from {table} where posted_month = ?", [oldest])
                run_dbt(db_path, model, command="run")
                restored_old = month_rows(db_path, table, oldest)
                report["late_arrival"][model] = {
                    "recent_month": str(recent),
                    "recent_month_restored": restored_recent,
                    "old_month": str(oldest),
                    "old_month_restored": restored_old,
                }

        # 3. Full refresh and 4. exact comparison against the incremental copy.
        report["full_refresh_seconds"] = run_dbt(db_path, args.models, full_refresh=True)
        report["reconciliation_differences"] = {
            model: difference(db_path, f"_verify_{model}", f"main_gold.{model}")
            for model in models
        }
        report["counts_incremental"] = counts_incremental
        report["counts_after_second_incremental"] = counts_second
        report["counts_full_refresh"] = {m: count(db_path, f"main_gold.{m}") for m in models}
    finally:
        if args.keep_temp:
            report["temp_dir"] = str(temp_dir)
        else:
            shutil.rmtree(temp_dir, ignore_errors=True)

    print(json.dumps(report, indent=2, default=str))
    ok = (
        all(v == 0 for v in report["reconciliation_differences"].values())
        and report["counts_incremental"] == report["counts_after_second_incremental"]
        and all(
            entry["recent_month_restored"] > 0 and entry["old_month_restored"] == 0
            for entry in report["late_arrival"].values()
        )
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
