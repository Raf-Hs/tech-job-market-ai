# Operations Runbook

Operational procedures for the technology job market pipeline. The observability
history lives in the `observability` schema of
`data/warehouse/tech_jobs.duckdb`.

## 1. Execution contract

| Outcome | Exit code | Run status | Where to look |
| --- | ---: | --- | --- |
| All sources and optional steps succeed | 0 | `success` | `obs.py history` |
| At least one source failed | 1 | `failed` | `obs.py history`, failed `source_events` |
| Anomaly threshold requested and reached (`--fail-on-anomalies`) | 2 | `failed` | `obs.py anomalies` |
| dbt / forecast / analysis / export step failed | child process code | `failed` | `pipeline_runs.error_type` |
| Unknown source name | `SystemExit` | no run created | CLI message |
| Process killed | none | `running` until reconciled | `obs.py reconcile` |

Every run records: run id, pipeline name, started/completed timestamps,
duration, environment, git commit, sources attempted/succeeded/failed, datasets
written, rows written and error type/message.

## 2. Normal operation

```bash
# Full pipeline
python scripts/run_pipeline.py --source all --continue-on-error \
    --with-dbt --with-forecast --with-analysis --with-exports

# Ingest only
python scripts/run_pipeline.py --source all --continue-on-error

# Rebuild the warehouse from current Bronze
python -m dbt.cli.main build --project-dir dbt_project --profiles-dir dbt_project
```

Observability is recorded by default. Use `--no-observability` only for
throwaway runs (for example, during taxonomy experiments).

## 3. Health check

```bash
python scripts/obs.py status          # counts, success rate, anomalies, stale datasets
python scripts/obs.py history         # recent runs
python scripts/obs.py sources         # last attempt/success, consecutive failures
python scripts/obs.py datasets        # freshness and volume change per dataset
python scripts/obs.py anomalies       # active anomalies (last 14 days)
python scripts/obs.py quality         # dbt quality history
python scripts/check_freshness.py     # Bronze freshness vs 48h
```

Or open the dashboard's **Operations** tab (`streamlit run dashboard/app.py`).

## 4. Failure handling

### A source failed

1. `python scripts/obs.py history --limit 5` and find the failed run.
2. `python scripts/obs.py sources` to see consecutive failures.
3. Reproduce the single source: `python scripts/run_pipeline.py --source <id>`.
4. Fix the cause (network, API change, credentials, code) and rerun.
5. A successful rerun resets `consecutive_failures` to 0.

The pipeline continues with other sources only with `--continue-on-error`; the
run is still marked failed and exits 1.

### An abandoned run is stuck in `running`

A killed process cannot close its run. The next pipeline run reconciles runs
older than 6 hours automatically. Manually:

```bash
python scripts/obs.py reconcile --hours 6
```

Recent runs are never touched.

### A schema change is detected

`schema_change` is a warning anomaly. Check the source or dbt change:

```bash
python scripts/obs.py anomalies --severity warning
python -m dbt.cli.main build --project-dir dbt_project --profiles-dir dbt_project
```

If a dbt contract is enforced on the model, the build fails instead of drifting.

### Record volume dropped or reached zero

1. `python scripts/obs.py datasets --source <source>`.
2. Confirm whether the source genuinely returned fewer records; a smaller
   number is not by itself an incident.
3. Volume rules require at least 3 prior runs and a median of 20 records.
4. If real, rerun the source and check `obs.py anomalies` afterwards.

### Data is stale

```bash
python scripts/check_freshness.py
python scripts/run_pipeline.py --source <stale_source>
```

### Late-arriving records or a bad incremental state

The incremental facts reprocess a 24-month lookback. For older corrections:

```bash
python -m dbt.cli.main build --project-dir dbt_project --profiles-dir dbt_project \
    --select fct_job_postings fct_salary_observations --full-refresh
python scripts/verify_incremental.py
```

### dbt quality check failed

```bash
python -m dbt.cli.main build --project-dir dbt_project --profiles-dir dbt_project
```

The failing test name identifies the model and rule. `mart_data_quality` in the
dashboard summarises the current state. Contracts fail on structural changes;
singular tests fail on cross-table inconsistencies.

## 5. Data safety

- DuckDB allows **one writer**. Do not run `dbt build` and the observability CLI
  at the same time.
- The dashboard opens the warehouse read-only and can run alongside.
- Never commit `data/`: downloaded sources and postings stay local.

## 6. Infrastructure status

| Component | Status | Blocker | What to run when available |
| --- | --- | --- | --- |
| Docker Compose | **Not executed** | Docker daemon unavailable | `docker compose up -d` |
| Airflow | **Not executed** | Needs the Compose stack | `airflow dags test tech_job_market_ai` |
| PySpark / Delta | **Not executed** | No Java runtime | `spark-submit` in `spark/Dockerfile` |
| PostgreSQL | **Not executed** | Needs Docker | Compose service health check |

These are configured and documented, not validated. Do not describe them as
operational until they run and their behaviour is recorded.

## 7. Known limitations

- No external pager or alert integration; failures surface in the CLI exit code,
  the dashboard and (when deployed) the Airflow task state.
- Anomaly rules are transparent heuristics, not statistically calibrated.
- History is local to the DuckDB file; prune with `obs.py prune --days 730`.
- Airflow retry behaviour is untested in this environment.
