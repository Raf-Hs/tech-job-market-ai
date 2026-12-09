# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
semantic versioning.

## [Unreleased]

### Added

- O*NET abilities, knowledge and RIASEC interests (3 new Bronze datasets) with a SOC-level profile and four new exposure/wage correlations.
- Eight World Bank human-capital and technology indicators, plus country indicator context and a heuristic technology-readiness comparison (`mart_country_indicator_context`, `mart_country_tech_readiness`).
- Demand-vs-employment comparison by role (`mart_role_demand_vs_employment`) with posting concentration and a dashboard view.
- Reproducible analytical reports: `scripts/analytics.py` regenerates eight key findings with metric definitions, sources, filters, methodology, sample sizes and limitations into `docs/reports/`.
- Skills intelligence: source-adjusted annual skill momentum, yearly skill-pair
  co-occurrence and skill-role shifts (`mart_skill_momentum`,
  `mart_skill_pair_trends`, `mart_skill_role_shift`), with `docs/SKILLS_INTELLIGENCE.md`
  and a dashboard momentum view.
- Reliability: abandoned-run reconciliation (`obs.py reconcile`, automatic
  at pipeline start), automatic source-health refresh, an execution contract
  and an operations runbook, plus an 8-test failure-injection suite.
- Incremental dbt facts (`fct_job_postings`, `fct_salary_observations`) with a
  24-month lookback, full-refresh support and a reconciliation verifier
  (`scripts/verify_incremental.py`, `docs/INCREMENTAL_PROCESSING.md`).
- Data observability: DuckDB `observability` schema with a pipeline run registry,
  per-dataset metrics, dbt quality history, source health, explainable anomaly
  detection and retention pruning; `scripts/obs.py` CLI and a Streamlit
  Operations tab with drill-down (`docs/DATA_OBSERVABILITY.md`).
- Posting quality intelligence: canonical employer/title identity, cross-source
  duplicate detection, a measured source quality scorecard and country-source
  coverage (`int_posting_canonical`, `mart_posting_duplicates`,
  `mart_source_quality_scorecard`, `mart_country_source_coverage`), with
  dashboard views and `docs/JOB_POSTING_QUALITY.md`.
- Jobicy and Himalayas posting adapters (catalogue now 24 sources) and CES
  average hourly earnings series.
- Salary evolution, industry wage index, role momentum and country skill
  specialisation marts.
- Backtested forecasting module (`src/tech_jobs/forecast.py`) and
  `scripts/run_forecasts.py`, writing `mart_posting_forecast`.
- Outlook dashboard tab with forecast intervals, role momentum and wage index.
- Comparisons and forecasts documentation.
- Posting-level fact `fct_job_postings` with grain and source-integrity tests.
- Per-dataset Bronze `_manifest.json` and `scripts/check_freshness.py` with unit
  tests.
- Reusable `between_bounds` dbt generic test applied to bounded indices.
- Data quality checks for salary plausibility, exposure coverage and posting
  duplicates.
- Dashboard snapshot/quality status and CSV downloads.
- Architecture decision records, Makefile, CONTRIBUTING and CHANGELOG.
- Unit tests for storage atomicity, freshness and the ingestion registry.
- Exposure-vs-outcomes analysis with bootstrap intervals, OLS robust standard
  errors and explicit confounders (`scripts/run_exposure_analysis.py`).
- Statistical helpers in `src/tech_jobs/stats.py` with unit tests.
- Contracts: enforced dbt contracts on six critical models, with reusable
  `null_share_below` and `unique_combination_of_columns` tests and three
  cross-table reconciliation tests.
- Forecast audit: MASE and sMAPE metrics, expanding/sliding-window backtests,
  and `--with-forecast` / `--with-analysis` flags wired into the CLI and the
  Airflow DAG.
- Skill intelligence marts: skill co-occurrence (support, confidence, lift),
  skill-salary associations with sample thresholds, and a skill-role penetration
  matrix, with dashboard views.
- CI now runs the full dbt graph with empty sources (`dbt build --empty`) and the
  dashboard smoke test; ruff is blocking. Empty-source schemas are exported from
  real Bronze metadata, so no data is fabricated or committed.

### Fixed

- Currency join fan-out: a duplicated USD row in `int_fx_rates` multiplied USD
  salary observations (7,295 rows for 4,099 postings). Fixed with a unique
  currency set, a dbt uniqueness test and a singular salary-grain test. This
  corrected the median salary ($156,000 -> $142,023) and the AI-skill salary
  association (-0.6% -> +13.2%).
- Bronze reads are portable on Windows and no longer double count snapshots
  plus the latest pointer.

## [1.0.0] - 2026-12-04

### Added

- Medallion pipeline: Python ingestion into Parquet Bronze, dbt Silver and Gold.
- 14 real data sources, including BLS OEWS/Projections/CES/JOLTS, O*NET 29.3,
  Eloundou GPT exposure, Felten AIOE, World Bank, ILOSTAT, INEGI ENOE and four
  public posting sources.
- 7 dimensions, 10 facts and 10 analytics marts, including a posting-level fact.
- Composite AI exposure, automation, augmentation and displacement-risk indices
  with all weights exposed as dbt variables.
- Streamlit dashboard with country, occupation, skill, industry and time
  filters and the nine required visualisations.
- Airflow DAG, Docker Compose stack, Spark/Delta scale-out job and GitHub Actions.
- Pytest suite covering text classification, storage, seeds, warehouse rules and
  the dashboard.
- Generated data source catalog and data dictionary.
- Executive report and full documentation set.

### Fixed

- Felten AIOE (2010 SOC) is crosswalked to 2018 SOC before joining.
- AI-skill adoption counts distinct postings instead of skill mentions.
- Implausible extracted salaries are flagged before computing medians.
- Roles without a dedicated SOC report null official employment, not zero.
