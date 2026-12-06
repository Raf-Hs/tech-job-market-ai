# Architecture

## 1. Goals and constraints

The platform must ingest heterogeneous public labour-market data, preserve raw
records, produce a tested analytical warehouse and answer questions about AI's
impact on technology careers. It must run reproducibly on a laptop without cloud
credentials, while keeping a credible scale-out path.

The build environment has no Docker daemon and no Java runtime. The architecture
therefore separates **validated local components** from **provided but unexecuted
deployment components**, and documents which is which.

## 2. Medallion layers

### Bronze -- raw, immutable, traceable

`src/tech_jobs/ingestion/` contains one adapter per source. Every adapter
downloads or reads the source, preserves source fields, adds lineage columns
(`_ingested_at`, `_source_id`, `_source_url`, `_batch_id`, `_pipeline_version`,
`_record_hash`) and calls `src/tech_jobs/storage.py`.

Each write produces:

```
data/bronze/<source>/<dataset>/
    <batch_id>/part-000.parquet     immutable batch
    latest/part-000.parquet         atomic pointer to the newest batch
    _manifest.json                 rows, schema hash, source URL, timestamp
```

The atomic `latest/` pointer gives idempotent, incremental behaviour: reruns
produce a new batch and only swap the pointer after the write succeeds. dbt
sources read `latest/*.parquet`, so the warehouse always sees a consistent
snapshot. Rejected records are never silently dropped: adapters raise or log
counts, and the pipeline CLI records failures in a JSON report.

### Silver -- standardised and enriched

dbt staging views cast types, normalise SOC codes to compact 6 digits, map country
codes and union posting sources with `union all by name`. Intermediate tables
derive:

- O*NET SOC features: cognitive profile, routine intensity, human-judgment
  profile, social interaction, physical intensity, technology-skill counts.
- Occupation exposure: Eloundou and Felten measures, percentiles and the three
  composite indices.
- Role bridges: SOC-to-role proxy weights and primary-role ownership.
- Role official employment and projections.
- Posting demand, skill demand, country macro, FX rates, ILOSTAT and Mexico
  aggregates.

### Gold -- dimensional model and analytics marts

Contracts are enforced on six critical models (`int_fx_rates`,
`fct_job_postings`, `fct_salary_observations`, `fct_occupation_employment`,
`mart_role_ai_exposure`, `dim_role`). See
[docs/DATA_CONTRACTS.md](DATA_CONTRACTS.md) for the severity policy and the
reconciliation invariants.

Star schema in `dbt_project/models/marts/`:

| Type | Tables |
| --- | --- |
| Dimensions | `dim_date`, `dim_country`, `dim_occupation`, `dim_role`, `dim_skill`, `dim_industry`, `dim_data_source` |
| Facts | `fct_occupation_employment`, `fct_job_postings`, `fct_role_demand`, `fct_skill_demand`, `fct_labor_market_monthly`, `fct_country_context`, `fct_salary_observations`, `fct_mexico_employment`, `fct_country_occupation`, `fct_industry_ai_exposure` |
| Marts | `mart_role_ai_exposure`, `mart_country_comparison`, `mart_skill_trends`, `mart_salary_benchmarks`, `mart_posting_trends`, `mart_displacement_risk`, `mart_ai_skill_adoption`, `mart_mexico_vs_us`, `mart_executive_kpis`, `mart_data_quality` |

`mart_data_quality` is itself a data product: every row records a check, the
number of rows checked, the number of issues, the status and a human description.

## 3. Component diagram

```mermaid
flowchart TB
    subgraph Ingest["Ingestion (Python)"]
        A1[HTTP client<br/>retries, UA, caching]
        A2[Source adapters]
        A3[Bronze writer<br/>batch + latest + manifest]
        A1 --> A2 --> A3
    end

    subgraph Transform["Transformation (dbt)"]
        T1[Staging views]
        T2[Intermediate tables]
        T3[Dimensions / facts]
        T4[Analytics marts]
        T5[dbt tests + singular tests]
        T1 --> T2 --> T3 --> T4
        T5 -.tests.-> T1
        T5 -.tests.-> T3
    end

    subgraph Orchestrate["Orchestration"]
        O1[Airflow DAG<br/>monthly]
        O2[run_pipeline.py CLI]
        O1 --> O2
    end

    subgraph Serve["Serving"]
        S1[(DuckDB warehouse)]
        S2[Streamlit dashboard]
        S3[Parquet / CSV exports]
    end

    A3 --> T1
    Transform --> S1
    S1 --> S2
    S1 --> S3
    O2 --> Ingest
    O2 --> Transform
```

## 4. Key design decisions

| Decision | Rationale | Consequence |
| --- | --- | --- |
| DuckDB + dbt-duckdb as the local engine | Single-file OLAP warehouse, no server, fast columnar scans, testable in CI | Scale-out to Spark/Delta is a separate, documented path |
| Parquet Bronze with atomic `latest` pointer | Preserves originals, supports incremental batches, keeps dbt inputs stable | Disk usage grows with batches; a retention policy is on the roadmap |
| Seeds as taxonomies | Every classification is reviewable, versioned and testable | Taxonomy changes require a dbt seed rebuild |
| Primary-owner SOC mapping | Prevents double counting official employment across overlapping roles | Some roles (data analyst, ML/AI engineer) have no official employment |
| Exposure proxy weights, renormalised on missing components | Uses the best available evidence without inventing values | Coverage is reported per role; comparability is documented |
| Salary plausibility bounds after FX conversion | Regex extraction produces occasional absurd values | Medians exclude parse errors; the raw values remain in the fact |
| PostgreSQL only for Airflow metadata | Keeps the analytical store simple; Postgres is an orchestration dependency | Not used as the analytical warehouse |
| Streamlit over Power BI | Open source, reproducible, testable with AppTest | Less enterprise governance than Power BI |

## 5. Idempotency, incremental processing and lineage

- **Idempotency:** a source run produces a deterministic batch id per run and an
  atomic pointer swap. dbt tables are rebuilt from the current snapshot, so a
  rerun converges to the same state for the same inputs.
- **Incrementality:** ingestion is incremental at the source-snapshot level
  (cached downloads, new batches). Two facts (`fct_job_postings`,
  `fct_salary_observations`) are dbt incremental models with a 24-month
  lookback and `delete+insert` on a single key; all other models are views or
  tables. Reconciliation against a full refresh is exact, and the measured
  runtime benefit at this scale is negligible (see
  [INCREMENTAL_PROCESSING.md](INCREMENTAL_PROCESSING.md)).
- **Lineage:** every Bronze row carries source URL and batch id; `dim_data_source`
  records the catalog entry; dbt's manifest and `target/` provide model-level
  lineage; the docs generator reads the same catalog so documentation cannot
  drift.

## 6. Quality and failure handling

- HTTP client retries with exponential backoff and a polite user agent.
- Per-source failure isolation via `--continue-on-error` and a JSON run report.
- dbt schema tests: not-null, unique, accepted values.
- Singular tests: fact grain uniqueness, exposure bounds, non-negative
  employment.
- Warehouse integration tests in Pytest: referential integrity, grain
  uniqueness, bounded indices, no fabricated official employment for derived
  roles, KPI completeness, zero failed quality checks.
- Dashboard smoke tests with Streamlit `AppTest`.
- Airflow quality gate fails the DAG if `mart_data_quality` has a `fail` row.

## 7. Observability

A lightweight observability layer records what the pipeline actually did in an
`observability` schema of the DuckDB warehouse (separate from dbt-managed
schemas, so history survives rebuilds).

| Object | Content |
| --- | --- |
| `pipeline_runs` | Status, timings, environment, git commit, source and row counts, errors |
| `source_events` | Per-source attempt status, duration, rows and error |
| `dataset_metrics` | Records, duplicates, nulls, columns, schema hash and freshness per write |
| `quality_results` | dbt test outcomes imported from `run_results.json` |
| `anomalies` | Explainable alerts with observed value and expected range |
| `source_health` | Last attempt/success, consecutive failures, rolling volume |

Recording is automatic in `scripts/run_pipeline.py` (disable with
`--no-observability`). Historical data can be imported with
`scripts/obs.py collect-manifest` and `collect-dbt`. Anomaly rules use fixed
thresholds from `config/settings.yaml`; no machine learning is applied to a
handful of runs. The same layer is exposed through the CLI and the Streamlit
Operations tab. Details in [DATA_OBSERVABILITY.md](DATA_OBSERVABILITY.md).

## 8. Deployment topology

Local (validated):

```
Python venv -> scripts/run_pipeline.py -> data/bronze -> dbt build -> DuckDB -> Streamlit
```

Containerized (provided, not executed here):

```
docker compose:
  postgres            Airflow metadata
  airflow-webserver   UI :8080
  airflow-scheduler   runs the DAG
  pipeline            one-off ingestion + dbt + exports
  dashboard           Streamlit :8501
```

Spark/Delta scale-out: `spark/jobs/onet_silver_features.py` reads Bronze Parquet
and writes a Delta Silver table inside a Spark container.

## 9. Security and configuration

- No credentials are required for the validated sources. Optional `BLS_API_KEY`
  is read from the environment and never committed.
- `.env` is gitignored; `.env.example` documents variables.
- `data/` is gitignored to avoid redistributing microdata or full postings.
- The Airflow Compose file uses development credentials and is explicitly not
  production-hardened.
