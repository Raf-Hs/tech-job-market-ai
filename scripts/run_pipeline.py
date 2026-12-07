"""End-to-end pipeline CLI.

Usage (from the repository root):

    python scripts/run_pipeline.py --list
    python scripts/run_pipeline.py --source all --continue-on-error
    python scripts/run_pipeline.py --source bls_oews,onet --force
    python scripts/run_pipeline.py --source all --with-dbt --with-exports

The CLI is the reproducible entry point used by local runs, tests and Airflow.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tech_jobs import observability as obs  # noqa: E402
from tech_jobs.config import PROJECT_ROOT, get_settings, source_registry  # noqa: E402
from tech_jobs.ingestion import ADAPTERS, DEFAULT_ORDER  # noqa: E402
from tech_jobs.logging_utils import configure_logging, get_logger  # noqa: E402

LOG = get_logger("pipeline")


def _parse_sources(value: str) -> list[str]:
    if value.strip().lower() in {"all", "*"}:
        return list(DEFAULT_ORDER)
    requested = [s.strip() for s in value.split(",") if s.strip()]
    unknown = [s for s in requested if s not in ADAPTERS]
    if unknown:
        raise SystemExit(f"Unknown source(s): {', '.join(unknown)}. Use --list to see options.")
    return requested


def _run_dbt() -> int:
    cmd = [
        sys.executable,
        "-m",
        "dbt.cli.main",
        "build",
        "--project-dir",
        str(PROJECT_ROOT / "dbt_project"),
        "--profiles-dir",
        str(PROJECT_ROOT / "dbt_project"),
    ]
    LOG.info("Running dbt: %s", " ".join(cmd))
    return subprocess.call(cmd, cwd=PROJECT_ROOT)


def _run_exports() -> int:
    cmd = [sys.executable, str(PROJECT_ROOT / "scripts" / "export_outputs.py")]
    LOG.info("Running exports: %s", " ".join(cmd))
    return subprocess.call(cmd, cwd=PROJECT_ROOT)


def _run_script(name: str) -> int:
    cmd = [sys.executable, str(PROJECT_ROOT / "scripts" / name)]
    LOG.info("Running %s: %s", name, " ".join(cmd))
    return subprocess.call(cmd, cwd=PROJECT_ROOT)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Tech job market + AI data pipeline")
    parser.add_argument("--source", default="all", help="Comma-separated source ids, or 'all'")
    parser.add_argument("--list", action="store_true", help="List registered sources and exit")
    parser.add_argument("--force", action="store_true", help="Bypass download caches")
    parser.add_argument(
        "--continue-on-error",
        action="store_true",
        help="Record a failed source and continue with the remaining sources",
    )
    parser.add_argument("--with-dbt", action="store_true", help="Run dbt build after ingestion")
    parser.add_argument("--with-forecast", action="store_true", help="Run backtested forecasts after dbt")
    parser.add_argument("--with-analysis", action="store_true", help="Run the exposure-vs-outcomes analysis after dbt")
    parser.add_argument("--with-exports", action="store_true", help="Export dashboard marts after dbt")
    parser.add_argument("--no-observability", action="store_true",
                        help="Do not record this run in the observability registry")
    parser.add_argument("--fail-on-anomalies", choices=["never", "warning", "critical"],
                        default="never", help="Exit non-zero when detected anomalies reach this severity")
    parser.add_argument("--json-report", help="Write a JSON run summary to this path")
    args = parser.parse_args(argv)

    configure_logging()
    get_settings().ensure_dirs()

    if args.list:
        registry = source_registry()
        for source in DEFAULT_ORDER:
            meta = registry.get(source, {})
            print(f"{source:24s} {meta.get('status', 'validated'):20s} {meta.get('name', '')}")
        return 0

    sources = _parse_sources(args.source)
    run_id = None
    if not args.no_observability:
        reconciled = obs.reconcile_stale_runs(older_than_hours=6)
        if reconciled:
            LOG.warning("Reconciled %s abandoned run(s) left in 'running' state", reconciled)
        run_id = obs.start_run("tech_job_market_ai", metadata={"sources": sources})
    summary = []
    started = time.time()
    failures = 0
    attempted = succeeded = failed = 0
    datasets_written = rows_written = 0
    for source in sources:
        LOG.info("=" * 78)
        LOG.info("Source %s", source)
        t0 = time.time()
        source_started = obs.utc_now()
        attempted += 1
        try:
            results = ADAPTERS[source](force=args.force)
            rows = sum(r.rows for r in results)
            if run_id:
                obs.record_source_event(
                    run_id, source, "success",
                    started_at=source_started, finished_at=obs.utc_now(),
                    rows_written=rows, dataset_count=len(results),
                )
                obs.record_dataset_writes(run_id, [r.as_dict() for r in results])
            succeeded += 1
            datasets_written += len(results)
            rows_written += rows
            summary.append(
                {
                    "source": source,
                    "status": "success",
                    "rows": rows,
                    "seconds": round(time.time() - t0, 1),
                    "datasets": [r.as_dict() for r in results],
                }
            )
            LOG.info("OK %s rows=%s in %.1fs", source, rows, time.time() - t0)
        except Exception as exc:
            failures += 1
            failed += 1
            if run_id:
                obs.record_source_event(
                    run_id, source, "failed",
                    started_at=source_started, finished_at=obs.utc_now(), error=exc,
                )
            LOG.exception("Source %s failed", source)
            summary.append(
                {
                    "source": source,
                    "status": "failed",
                    "rows": 0,
                    "seconds": round(time.time() - t0, 1),
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )
            if not args.continue_on_error:
                break

    def _close(status: str, error: BaseException | None = None) -> None:
        if run_id:
            obs.finish_run(
                run_id, status, error=error,
                sources_attempted=attempted, sources_succeeded=succeeded,
                sources_failed=failed, datasets_written=datasets_written,
                rows_written=rows_written,
            )
            obs.refresh_source_health()

    elapsed = round(time.time() - started, 1)
    report = {
        "sources": summary,
        "failures": failures,
        "elapsed_seconds": elapsed,
    }
    print(json.dumps(report, indent=2, default=str))
    if args.json_report:
        path = Path(args.json_report)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")

    if failures:
        _close("failed", RuntimeError(f"{failures} source(s) failed"))
        return 1

    if args.with_dbt:
        code = _run_dbt()
        if run_id:
            target = PROJECT_ROOT / "dbt_project" / "target"
            try:
                quality = obs.collect_dbt_results(
                    target / "run_results.json", target / "manifest.json", run_id=run_id
                )
                found = obs.detect_anomalies(run_id=run_id)
                LOG.info("Observability: %s quality results, %s anomalies",
                         quality["tests"], len(found))
                if args.fail_on_anomalies != "never" and found:
                    order = {"info": 0, "warning": 1, "critical": 2}
                    worst = max(order[a["severity"]] for a in found)
                    if worst >= order[args.fail_on_anomalies]:
                        _close("failed", RuntimeError("anomaly severity threshold reached"))
                        return 2
            except FileNotFoundError as exc:
                LOG.warning("dbt artifacts unavailable for observability: %s", exc)
        if code != 0:
            _close("failed", RuntimeError(f"dbt build exited with {code}"))
            return code
    if args.with_forecast:
        code = _run_script("run_forecasts.py")
        if code != 0:
            _close("failed", RuntimeError(f"forecast exited with {code}"))
            return code
    if args.with_analysis:
        code = _run_script("run_exposure_analysis.py")
        if code != 0:
            _close("failed", RuntimeError(f"analysis exited with {code}"))
            return code
    if args.with_exports:
        code = _run_exports()
        if code != 0:
            _close("failed", RuntimeError(f"exports exited with {code}"))
            return code
    _close("success")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
