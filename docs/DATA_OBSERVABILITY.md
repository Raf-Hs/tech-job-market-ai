# Data Observability

> Implemented and executed on the 2026-12-06 snapshot. History lives in the
> `observability` schema of `data/warehouse/tech_jobs.duckdb` (gitignored).

## 1. Questions the layer answers

| Question | Where |
| --- | --- |
| Did the pipeline execute successfully? | `pipeline_runs.execution_status` |
| Which datasets were processed? | `dataset_metrics` |
| How many records were ingested? | `dataset_metrics.records_written` |
| Did record volumes change unexpectedly? | `anomalies` (`zero_records`, `volume_drop`, `volume_spike`) |
| Are datasets fresh? | `datasets` CLI, dashboard freshness view |
| Did schemas change? | `anomalies` (`schema_change`), `schema_hash` history |
| Did duplicate or null rates increase? | `anomalies` (`duplicate_rate`, `null_rate`) |
| Did data quality deteriorate? | `quality_results`, `quality_by_run` |
| Which source caused a failure? | `source_events`, `source_health` |
| Can the current run be compared to history? | `history`, `datasets`, `sources` |

## 2. Architecture

```mermaid
flowchart LR
    P[run_pipeline.py] -->|start/finish, source events, dataset writes| O[(observability schema<br/>DuckDB)]
    M[ingestion_manifest.jsonl] -->|collect-manifest| O
    D[dbt run_results + manifest] -->|collect-dbt| O
    O -->|detect| A[anomalies]
    O --> H[source_health]
    O --> C[scripts/obs.py CLI]
    O --> S[Streamlit Operations tab]
```

Design principles:

- **Idempotent registration.** Every table has a natural primary key and writes
  use `insert or replace`; re-collecting the same artifacts never duplicates.
- **Explainable detection.** Fixed statistical rules, no machine learning on a
  handful of runs.
- **No external service.** Local DuckDB only; no cloud monitoring dependency.
- **Durable across dbt rebuilds.** The schema is outside the dbt-managed
  `main_gold` / `main_silver` schemas.
- **Honest provenance.** Imported history is marked
  `execution_environment = 'imported-manifest'`.

## 3. Schema

| Table / view | Grain | Purpose |
| --- | --- | --- |
| `pipeline_runs` | `run_id` | Status, timings, environment, git commit, source and row counts, error type/message |
| `source_events` | `run_id`, `source_name` | Per-source attempt: status, duration, rows, datasets, error |
| `dataset_metrics` | `run_id`, `source_name`, `dataset_name`, `batch_id` | Records written, duplicates, nulls, columns, schema hash, freshness, write time |
| `quality_results` | `run_id`, `test_unique_id` | dbt test status, severity, failures, execution time, message |
| `anomalies` | `anomaly_id` | Type, severity, observed value, expected range, explanation, detection time |
| `source_health` | `source_name` | Last attempt/success, consecutive failures, rows last run, rolling median, volume change |
| `quality_by_run` (view) | `run_id` | Passed / warned / failed dbt checks per run |

## 4. How data is recorded

### Live pipeline runs

`scripts/run_pipeline.py` registers a run by default (`--no-observability`
disables it), records each source event and each dataset write, and closes the
run with success/failed status. When `--with-dbt` is used, dbt test results are
attached to the same run and anomaly detection runs immediately.

### Imported history

`python scripts/obs.py collect-manifest` imports the append-only ingestion
manifest (runs and writes) and `collect-dbt` imports the latest dbt artifacts.
This recovers history that predates the observability layer without pretending
it was recorded live.

## 5. Anomaly rules

Thresholds live in `config/settings.yaml` under `observability` and can be
overridden per call.

| Rule | Trigger | Default severity |
| --- | --- | --- |
| `zero_records` | 0 records with a history median >= 20 | critical |
| `volume_drop` / `volume_spike` | absolute change vs historical median >= 50% (warning) or 80% (critical) | warning / critical |
| `stale_dataset` | freshness >= 48h (warning) or >= 168h (critical) | warning / critical |
| `schema_change` | schema hash differs from the previous run | warning |
| `duplicate_rate` | duplicate share >= 5% (warning) or 20% (critical) | warning / critical |
| `null_rate` | null cells >= 30% of cells | warning |
| `quality_check` | dbt test failed/error (critical) or warned (warning) | critical / warning |

Minimum history: volume rules require at least **3** prior runs and a median of
at least **20** records. Fewer runs means no volume alert, by design.

Every anomaly records: what happened, dataset, observed value, expected range,
severity and detection timestamp.

## 6. CLI

```bash
python scripts/obs.py status
python scripts/obs.py history --limit 20
python scripts/obs.py datasets --source hackernews_whoishiring
python scripts/obs.py sources
python scripts/obs.py quality --limit 20
python scripts/obs.py anomalies --severity critical
python scripts/obs.py collect-manifest
python scripts/obs.py collect-dbt
python scripts/obs.py detect --fail-on critical
python scripts/obs.py refresh-health
python scripts/obs.py prune --days 730
```

All commands accept `--json` and `--database`. `detect` and `anomalies` support
`--fail-on {never,warning,critical}` and exit with code 2 when the threshold is
reached, so they can gate a scheduler.

## 7. Dashboard

The Streamlit **Operations** tab shows: run counts and success rate with the
numerator/denominator, active anomalies by severity, stale datasets, execution
history and timeline, dataset freshness, record volume trends, source health,
quality history, active anomalies and a run drill-down (source events, dataset
writes, quality checks).

If the observability schema does not exist (for example a fresh CI warehouse),
the tab shows an informational message instead of failing.

## 8. Results in this build

Measured, not estimated:

| Metric | Value |
| --- | ---: |
| Runs recorded | 27 (24 success, 3 failed) |
| Runs imported from the ingestion manifest | 24 |
| Live runs recorded by the CLI | 3 |
| dbt runs with quality results | 2 |
| Quality checks recorded | 274 (137 per dbt run) |
| Quality failures | 0 |
| Datasets with metrics | 38 |
| Datasets with >= 2 runs | 16 |
| Datasets with >= 3 runs | 2 |
| Active anomalies | 0 |

The three failed runs are real historical ingestion failures imported from the
manifest (they predate this layer). **No real incident has produced an alert in
this build**: the anomaly rules are validated with controlled fixtures in
`tests/test_observability.py` (20 tests), not with production incidents.

Because only two datasets have three or more runs, volume anomaly detection is
not yet active for most datasets. This is the intended conservative behaviour,
not a claim that the data is anomaly-free.

## 9. Limitations

- **History is local.** It lives in the gitignored DuckDB file; losing the file
  loses history unless it is re-imported from the manifest and dbt artifacts.
- **No pager or external alerts.** Severity is exposed through the CLI exit code
  and the dashboard only. Airflow task failure is the only scheduler alert path,
  and Airflow is unvalidated in this environment.
- **No acknowledgement workflow.** "Active" means detected within the last 14
  days; there is no resolve/assign state.
- **Freshness is approximate.** It is computed from write timestamps, not from
  source publication dates.
- **Manifest linkage is approximate.** Writes are attached to source runs by
  time window; unmatched writes get their own synthetic run.
- **Quality history requires dbt artifacts.** If `target/run_results.json` is
  absent, no quality results are imported.
- **Single writer.** DuckDB allows one writer; do not run `dbt build` and the
  observer concurrently.
- **Retention is manual.** `prune` exists but is not scheduled.
- **Anomaly rules are heuristics.** They are transparent, not statistically
  calibrated; false positives and negatives are expected.
