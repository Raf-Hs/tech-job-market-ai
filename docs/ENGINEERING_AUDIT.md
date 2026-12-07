# Engineering Audit

Audit date: 2026-12-04. Scope: the repository as built in this environment
(Windows, Python 3.12, no Docker daemon, no Java runtime, no cloud credentials).

This audit separates what was **executed and verified** from what was
**implemented but not executed here**. The distinction is deliberate: a
configuration file is not evidence that a service runs.

## 1. Inventory

| Item | Count | Evidence |
| --- | --- | --- |
| Catalogued data sources | 24 | `config/sources.yaml`, `dim_data_source` |
| Sources ingested | 16 (15 validated + 1 with limits) | Bronze manifests |
| Bronze datasets | 34 | `data/bronze/*/*/latest` |
| Bronze rows | 824,963 | Parquet row counts |
| dbt models | 74 | `dbt ls` |
| dbt nodes (models, seeds, tests) | 237 | `dbt build` -- all pass |
| Pytest tests | 145 | `pytest -q` -- all pass |
| Gold tables | 44 | DuckDB `main_gold` |
| Dashboard tabs | 9, containing the 9 required views plus outlook and operations | Streamlit AppTest |
| Documentation pages | 8 + README | `docs/` |

## 2. What was executed and verified

### Ingestion
- All adapters ran against live endpoints (or cached official downloads) and
  wrote immutable Bronze batches with lineage columns.
- BLS bulk and API, O*NET 29.3, Eloundou, Felten, World Bank, ILOSTAT, INEGI
  ENOE, Remotive, Arbeitnow, Remote OK, Jobicy, Himalayas and Hacker News all
  produced data.
- The ENOE ingestion used a cached official ZIP because the direct download URL
  was not stable; the source hash is stored in the Bronze rows.

### Transformation
- `dbt build` completed with **237/237 nodes passing**: 74 models, 12 seeds, 151 tests,
  schema tests and singular tests.
- Grain uniqueness, referential integrity and exposure bounds are enforced both
  as dbt tests and as Pytest integration tests.

### Application
- The Streamlit dashboard renders without exception under `AppTest`, with all
  seven tabs, four KPI cards and working filters.
- The export script wrote 44 Gold tables to Parquet plus a manifest.
- The observability layer was executed on real ingestion manifests and dbt
  artifacts: 27 runs registered (24 success, 3 historical failures), 274 dbt
  quality checks, 0 active anomalies. Anomaly rules are validated with
  controlled fixtures, not production incidents.

### Tests
- 145 Pytest tests pass: text classification, salary parsing, country mapping,
  seed consistency, storage atomicity, freshness evaluation, adapter registry,
  forecasting, warehouse business rules and dashboard smoke tests.

## 3. What was implemented but NOT executed

| Component | File(s) | Why not executed | What would validate it |
| --- | --- | --- | --- |
| Docker image | `Dockerfile` | Docker daemon unavailable | `docker build .` |
| Compose stack (Postgres, Airflow, dashboard) | `docker-compose.yml` | Same | `docker compose up` |
| Airflow DAG | `airflow/dags/tech_job_market_pipeline.py` | Requires Airflow scheduler | `airflow dags test tech_job_market_ai` |
| Spark + Delta job | `spark/jobs/onet_silver_features.py` | No Java runtime | `spark-submit` in the Spark image |
| PostgreSQL serving | Compose service | No Docker | Compose health check |
| GitHub Actions | `.github/workflows/ci.yml` | Runs on GitHub, not locally | First push / pull request |

These are documented as unvalidated in the README, the architecture and the
roadmap. The workflow definitions are syntactically valid YAML but their runtime
behaviour has not been observed.

## 4. Defects found and fixed during the build

The build was iterative; these are the substantive defects found by running the
code, not cosmetic edits:

1. **Reserved SQL keyword as CTE name.** `primary` is reserved in DuckDB; two
   models failed to parse. Renamed to `primary_owner`.
2. **Wrong SOC key format.** Exposure joined dashed SOC (`15-1252`) to compact
   SOC (`151252`), silently producing null indices for most roles. Fixed by
   joining on the normalised compact key.
3. **Felten AIOE uses 2010 SOC.** Most technology SOCs did not match at all. An
   explicit 2010->2018 crosswalk was added; many-to-one mappings are averaged.
4. **Reserved alias collision.** A CTE named `at` broke `at.alternate_title_count`.
5. **NULL propagation in the renormalised exposure formula.** The numerator still
   multiplied by a missing component, yielding null instead of the available
   component. Fixed with `coalesce(..., 0)`.
6. **Double-counted official employment risk.** Overlapping proxy SOCs per role
   would have inflated totals. A single primary-owner seed was introduced.
7. **Implausible salaries.** Regex extraction produced values such as INR 144 per
   year. Added an explicit USD plausibility flag and a minimum sample size for
   country medians.
8. **Inflated AI-skill share.** The denominator counted total postings once per
   skill mention. Rewritten to count distinct postings; the corrected 2025 share
   is 53.0%, not the earlier understated value.
9. **Zero instead of null for unmeasured employment.** Derived roles showed
   `0` official employment, which reads as "nobody works in this role". Changed
   to `NULL` with `official_measurement = 'not separately measured'`.
10. **Duplicate industry keys.** Felten's industry file splits some NAICS codes;
    aggregated to one row per code.

## 5. Data quality observations

From `mart_data_quality` (17 pass, 7 info, 0 fail) and the analysis:

- **Unknown location dominates postings.** 29,569 of 51,107 combined postings
  (58%) are `XX`. Country comparisons therefore reflect only identifiable
  postings.
- **Salary disclosure is selective.** About 10% of tech postings have an explicit
  salary. Salary findings are not representative.
- **Mexico posting coverage is thin.** Only 2 identifiable Mexican tech postings
  in the last 12 months. Mexico conclusions rely on ENOE and ILOSTAT, not
  postings.
- **Canada ILOSTAT coverage stops in 2014**, so its professional-share value is
  intentionally missing.
- **O*NET has no skills ratings for SOC 15-1252** in release 29.3, so software
  development's O*NET features come from 15-1251 and 15-1254 with reduced
  coverage.
- **BLS projections and OEWS differ slightly** in 2025 employment for the same SOC
  because they are separate products; they are never mixed in one measure.

## 6. Risks and technical debt

| Risk | Impact | Mitigation now | Next step |
| --- | --- | --- | --- |
| Source drift / API changes | Ingestion failure | Retries, per-source isolation, manifests | Contract tests and alerting |
| Bronze growth | Disk usage | Gitignored, batch layout | Retention policy and compaction |
| Taxonomy subjectivity | Classification bias | Seeds are versioned and reviewable | Inter-annotator validation |
| Exposure weights are chosen | Ranking sensitivity | Weights in dbt vars | Sensitivity report in the dashboard |
| Posting sample bias | Generalisation | Documented, never used as market totals | Add representative sources |
| Unvalidated Docker/Airflow/Spark | Deployment risk | Explicitly labelled | Run in CI with Docker |
| Airflow dev credentials | Security | Local-only compose | Secrets backend before any deployment |
| Dashboard reads a local file | Single-user | Read-only connection | Serve through a warehouse API |

## 7. Security review

- No secrets are committed. `.env` is gitignored; `.env.example` lists variables.
- The BLS API key is optional and read from the environment.
- The dashboard opens DuckDB read-only.
- Full job descriptions and ENOE microdata are not committed (`data/` ignored),
  respecting source terms and avoiding personal data redistribution.
- The Compose file uses development credentials (`airflow/airflow`, `admin/admin`)
  and must not be exposed publicly. This is stated in the file and the roadmap.

## 8. Reproducibility

- Python dependencies are pinned by lower bounds in `requirements.txt`; the
  actual environment versions are recorded in this audit's context
  (Streamlit 1.68, Plotly 7.2, pandas 3.1, DuckDB 2.0.1, dbt-duckdb).
- All taxonomies and crosswalks are seeds, not code constants.
- dbt vars hold every analytical weight.
- The source catalog is the single source of truth for documentation and the
  `dim_data_source` table.
- Network sources are snapshots; exact reproduction requires the same snapshot
  or the cached downloads under `data/_downloads`.

## 9. Verdict

The local analytical platform is **functionally complete and tested**: ingestion
is real, the warehouse builds cleanly, tests pass and the dashboard runs. The
containerized and distributed deployment paths are **complete as code but
unverified as runtime**, which is the honest status in an environment without
Docker or Java. Nothing in the analysis depends on those paths.
