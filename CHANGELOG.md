# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
semantic versioning.

## [Unreleased]

### Added

- Posting-level fact `fct_job_postings` with grain and source-integrity tests.
- Per-dataset Bronze `_manifest.json` and `scripts/check_freshness.py` with unit
  tests.
- Reusable `between_bounds` dbt generic test applied to bounded indices.
- Data quality checks for salary plausibility, exposure coverage and posting
  duplicates.
- Dashboard snapshot/quality status and CSV downloads.
- Architecture decision records, Makefile, CONTRIBUTING and CHANGELOG.
- Unit tests for storage atomicity, freshness and the ingestion registry.

### Fixed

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
