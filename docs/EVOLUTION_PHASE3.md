# Evolution Phase 3: Audit, Prioritization and Design

Date: 2026-12-07. Starting point: `main` at `7f9a976`, working tree clean.

## 1. Verified baseline

Measured in this environment, not assumed:

| Metric | Verified |
| --- | ---: |
| dbt models | 70 |
| dbt data tests | 137 |
| dbt seeds / sources | 12 / 37 |
| dbt nodes (`dbt build`) | 219/219 pass |
| Pytest tests | 126 collected |
| Ruff | clean |
| Gold tables | 40 |
| Catalogued sources | 24 |
| Incremental models | 2 (`fct_job_postings`, `fct_salary_observations`) |
| Dashboard tabs | 9 |

## 2. Infrastructure availability

| Component | Status in this environment | Evidence |
| --- | --- | --- |
| Docker daemon | **Unavailable** | `docker info` fails |
| Docker Compose CLI | Installed (v5.7.0) | `docker compose version` |
| Java | **Unavailable** | `java` not found |
| PySpark | **Unavailable** | import fails without Java |
| Airflow | Not installed locally | Requires the Compose stack |
| PostgreSQL | Not running | Requires Docker |

**Initiative 1 (execute the operational stack) is therefore blocked here.**
The blocker is environmental, not a code defect. What remains outstanding:
image builds, Compose startup, Airflow DAG execution, retry/failure behaviour in
Airflow, and Spark/Delta equivalence. This is recorded, not claimed as done.

## 3. Evaluation of the remaining initiatives

Scores 1-5 (5 = best). Maintenance is scored as ease of maintenance.

| Initiative | Business value | Engineering value | Feasibility here | Ease of maintenance | Risk | Decision |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1. Execute operational stack | 5 | 5 | 1 | 3 | Environment blocker | **Blocked**, documented |
| 2. End-to-end reliability | 5 | 5 | 5 | 4 | Medium (failure injection must not corrupt data) | **Selected** |
| 3. Historical labour intelligence | 5 | 3 | 5 | 4 | Medium (source mix confounds trends) | Next |
| 4. Advanced skills intelligence | 4 | 3 | 5 | 3 | Medium (sample thresholds, HN dominance) | After 3 |
| 5. Analytical reproducibility | 4 | 4 | 5 | 4 | Low | Parallel to 3-4 |

### Why Initiative 2 first

The operational stack cannot be executed, so the next-best evidence of
production readiness is the reliability of the pipeline lifecycle: repeat runs,
partial failure, recovery, missing sources, schema changes and stale runs. The
observability layer already records most of this, so the work is to close the
gaps and prove the behaviour with controlled failure injection rather than to
build a second monitoring system.

## 4. Initiative 2 design: end-to-end pipeline reliability

### 4.1 Execution contract

| Outcome | Exit code | Run status | Evidence |
| --- | ---: | --- | --- |
| All sources and optional steps succeed | 0 | `success` | `pipeline_runs` |
| At least one source failed | 1 | `failed` | `source_events` with error |
| Anomaly threshold requested and reached | 2 | `failed` | `anomalies` |
| dbt / forecast / analysis / export step failed | child code | `failed` | `error_type`, `error_message` |
| Unknown source name | `SystemExit` | no run created | CLI message |
| Process crash | none | `running` until reconciled | `obs.py reconcile` |

Every run records `run_id`, pipeline name, timestamps, duration, environment,
git commit, source counts, dataset and row counts, and error details.

### 4.2 Gaps found in the observability layer

1. **Abandoned runs.** A process killed mid-run leaves `execution_status =
   'running'` forever. There is no reconciliation command.
2. **No automated cleanup.** Nothing marks such runs as failed.
3. **Reliability behaviour is untested.** Partial failures, recovery and schema
   changes were only exercised at unit level, not through the pipeline CLI.

### 4.3 Implementation

- `reconcile_stale_runs(older_than_hours)` in `observability.py`, exposed as
  `obs.py reconcile --hours N`, and called automatically at the start of each
  pipeline run.
- A failure-injection test harness for `run_pipeline.main()` with fake adapters
  (no network), covering: initial run, repeated run, partial failure with
  `--continue-on-error`, recovery after failure, missing source, schema change,
  and empty-volume anomaly.
- `docs/OPERATIONS_RUNBOOK.md` documenting the contract, normal operation,
  failure handling and the blocked infrastructure items.

Late-arriving records, full refresh and incremental reconciliation are already
covered by `scripts/verify_incremental.py` (Phase 2); they are re-executed as
part of Phase 3 validation instead of being duplicated.

### 4.4 Acceptance criteria

- [x] Stale runs are reconciled; recent runs are untouched.
- [x] Reliability tests cover success, repetition, partial failure, recovery,
      missing source, schema change and zero-volume anomaly.
- [x] Existing suite and dbt build stay green.
- [x] Runbook documents the contract and the infrastructure blocker.
- [x] Changes committed and pushed with CI green.

## 5. Remaining roadmap

Initiative 3 (historical labour intelligence), Initiative 4 (advanced skills
intelligence) and Initiative 5 (analytical reproducibility) follow. Initiative 1
stays blocked until an environment with Docker and Java is available.

## 6. Initiative 2 result

Implemented `reconcile_stale_runs` (CLI `obs.py reconcile`, called automatically
at the start of each pipeline run), automatic source-health refresh at run close,
and an 8-test failure-injection suite covering initial run, repetition, partial
failure, recovery, missing source, schema change, zero-volume anomaly and stale
run reconciliation.

Actual results: `pytest` 135 tests pass, `dbt build` 219/219, ruff clean, CI
green. Late-arrival and full-refresh reconciliation were re-executed from
Phase 2 (`scripts/verify_incremental.py`) rather than duplicated.

Procedure documentation: [OPERATIONS_RUNBOOK.md](OPERATIONS_RUNBOOK.md).
