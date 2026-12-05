# Improvement Roadmap

Priorities are ordered by **credibility risk first, analytical value second,
scale third**. Every item states why it matters and how it would be validated.

## P0 -- Close the verification gaps (next 1-2 weeks)

| Item | Why | How to validate |
| --- | --- | --- |
| Run the Docker Compose stack | The deployment path is code-only today | `docker compose up`, Airflow UI green, dashboard reachable |
| Execute the Airflow DAG once | Scheduler/worker behaviour is unverified | `airflow dags test tech_job_market_ai 2026-12-01` |
| Run the Spark/Delta job | No Java in the build environment | `spark-submit` in the Spark image, Delta table readable |
| CI against a small data fixture | CI currently runs unit tests and `dbt parse` only | Add a tiny Parquet fixture and run `dbt build` in GitHub Actions |
| Secrets and auth | Compose uses development credentials | Move to Docker secrets / a vault, rotate defaults |
| Source contract tests | APIs change silently | Schema assertions per source; fail the DAG on drift |

## P1 -- Strengthen the analysis (next 1-2 months)

| Item | Why | How to validate |
| --- | --- | --- |
| More representative postings | The current panel is remote/tech/English-skewed | Add credential-based feeds (Adzuna, USAJOBS) if available; compare role shares |
| Posting history archive | Snapshots are overwritten at the source | Persist every batch and build a posting lifecycle table; measure dedupe |
| Industry mapping for postings | Industry filters cannot reach postings today | Employer-to-NAICS enrichment; coverage report |
| Finer Mexico mapping | SINCO groups developers and analysts | Manual crosswalk at 4-digit level with INEGI catalog; sensitivity analysis |
| O*NET gap for 15-1252 | Software development lacks skills ratings | Use detailed 15-1252.01/.02 rows if present; document the fallback |
| Weight sensitivity analysis | Exposure rankings depend on chosen weights | Grid over weights; report rank stability in the dashboard |
| Uncertainty for posting trends | Small monthly counts are noisy | Bootstrap confidence intervals per role/skill |
| Salary disclosure model | Only ~10% of postings disclose pay | Selection model or bounds analysis; compare with OEWS |

## P2 -- Platform maturity (next quarter)

| Item | Why | How to validate |
| --- | --- | --- |
| Incremental dbt models on facts | Full rebuilds get expensive | `is_incremental()` with unique-key tests and row-count reconciliation |
| SCD2 snapshots for taxonomies and sources | Classifications change over time | dbt snapshots + a test that history is preserved |
| Metrics layer | KPI definitions currently live in SQL | dbt Semantic Layer or a metrics mart with tests |
| Observability | Failures are only visible in logs | Elementary/dbt artifacts, Airflow alerts, Slack/email |
| Data contracts | Downstream consumers need guarantees | Contract YAML per mart, enforced in CI |
| OpenLineage | Column-level lineage across Python, dbt and Airflow | Marquez UI shows the full graph |
| Dashboard auth and caching | It is a single-user local app | Streamlit auth proxy, query caching, load test |
| Bronze retention/compaction | Batches grow without bound | Retention policy + manifest audit |

## P3 -- Scale and cloud (when justified)

| Item | Why | How to validate |
| --- | --- | --- |
| Delta Lake on object storage | Multi-writer, time travel | Databricks/Spark end-to-end run |
| Databricks Workflows + dbt | Managed orchestration and scale | Same tests green on the cloud target |
| Azure deployment (ADLS + Databricks + Power BI) | Enterprise serving | Terraform plan/apply in a sandbox subscription |
| Terraform infrastructure | Reproducible cloud | `terraform validate` + plan review |
| Cost monitoring | Cloud spend is easy to hide | Budget alerts, per-job tags |

## Deliberately not planned

- **Scraping Google Trends.** No stable API, opaque normalization, and search
  interest is not job demand.
- **Predicting displacement with ML.** There are no labels for "job automated";
  a model would launder assumptions into false precision.
- **Adding technologies without a purpose.** Kafka, a feature store or a vector
  database would not solve any current problem.
- **Committing downloaded data.** Licenses and personal data forbid it.

## Sequencing rationale

The analytical core is already reproducible and tested. The largest credibility
risk is that the containerized/distributed paths are unverified, so they come
first. The largest analytical risk is sample bias, so representative postings and
uncertainty quantification come next. Scale features are deferred until there is
a real data volume or multi-user need.
