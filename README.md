# AI and the Technology Job Market

An end-to-end data engineering platform that turns fragmented labour-market data
into evidence about how AI is reshaping technology careers. The pipeline ingests
public statistics, occupational databases, research exposure measures and job
postings into a Bronze/Silver/Gold lakehouse, builds a tested dimensional
warehouse with dbt, and serves an interactive dashboard.

All numbers in this repository come from real, traceable sources. Nothing is
fabricated, and sources that could not be accessed are documented as such rather
than simulated.

## Key findings (this data snapshot)

- **AI exposure is high across technology roles, but it is not the same as
  displacement.** The median role exposure index is **0.917** on a 0-1 scale.
  Exposure is highest for Web/UX design (1.00), Data science (0.99) and QA (0.95),
  and lowest for IT support (0.72).
- **Automation and augmentation are distinct, and they trade off.** Across roles
  they correlate **-0.64**. QA/testing (0.74 automation), other computer roles
  (0.72) and data engineering (0.71) sit on the automation side; IT management
  (0.81 augmentation), systems analysis (0.73) and data science (0.73) sit on the
  augmentation side.
- **Official US technology employment is 5.90 million** across occupations with a
  dedicated SOC, with **367.7 thousand projected annual openings**. BLS projects
  2025-2035 growth of **+8.3%** for these roles; data science (+26.5%),
  computer research (+21.8%) and cybersecurity (+21.0%) lead, while IT support is
  projected to shrink (-2.7%).
- **Technology postings in the collected panel rose 8.5% year over year**
  (3,491 vs 3,218 in the latest vs prior 12 months), but panel composition changes,
  so this is an observation, not a market-wide growth rate.
- **AI skills are spreading through postings.** Among distinct technology
  postings, the share mentioning at least one AI skill rose from **38.8% in 2024
  to 53.0% in 2025** (+14.1 percentage points). Postings that mention an AI skill
  also show a **13.2% higher** median explicit salary, but the association is
  confounded (US, seniority and role mix), not a causal premium.
- **Mexico's mapped technology employment is 558,414** (ENOE 2026 Q2, coarse
  SINCO mapping). The US-to-Mexico median wage ratio is 5.9x for software
  development and 3.2x for IT support, using official exchange rates.

## Architecture

```mermaid
flowchart LR
    subgraph Sources
        BLS[BLS OEWS / Projections / CES / JOLTS]
        ONET[O*NET 29.3]
        RES[Eloundou GPT exposure<br/>Felten AIOE]
        POST[Remotive / Arbeitnow<br/>Remote OK / HN Who is Hiring]
        MACRO[World Bank / ILOSTAT]
        MX[INEGI ENOE]
    end

    subgraph Bronze["Bronze (Parquet, immutable snapshots)"]
        B1[data/bronze/source/dataset/<br/>batch + latest pointer + manifest]
    end

    subgraph Silver["Silver (dbt: staging views + intermediate tables)"]
        S1[Standardised types, SOC normalisation,<br/>role bridge, exposure indices, demand aggregates]
    end

    subgraph Gold["Gold (dbt: star schema + marts)"]
        G1[Dimensions + facts]
        G2[AI exposure, country comparison, skills,<br/>salaries, Mexico vs US, KPIs, data quality]
    end

    subgraph Serve
        D[DuckDB warehouse]
        DASH[Streamlit dashboard]
        EXP[CSV / Parquet exports]
    end

    BLS --> B1
    ONET --> B1
    RES --> B1
    POST --> B1
    MACRO --> B1
    MX --> B1
    B1 --> S1 --> G1 --> G2 --> D
    D --> DASH
    D --> EXP
    AIR[Airflow DAG] -.orchestrates.-> B1
    AIR -.-> Silver
    AIR -.-> Gold
```

Full design details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Technology stack

| Layer | Local implementation (validated here) | Scale-out path (provided, not run here) |
| --- | --- | --- |
| Ingestion | Python 3.12, requests, pandas, pyarrow | same code in Docker |
| Storage | Parquet Bronze + DuckDB warehouse | Delta Lake on object storage |
| Transformation | dbt-core + dbt-duckdb | dbt on Databricks / Spark |
| Distributed compute | DuckDB (single node) | PySpark job in `spark/` |
| Orchestration | Airflow DAG in `airflow/dags` | Airflow on Docker Compose |
| Metadata database | DuckDB file | PostgreSQL (Airflow metadata) |
| Dashboard | Streamlit + Plotly | same |
| Testing | Pytest, dbt tests, Streamlit AppTest | GitHub Actions |
| CI/CD | GitHub Actions workflow | GitHub Actions |

Docker, Airflow, PostgreSQL and Spark are configured but were **not executed**
in the build environment (no Docker daemon, no Java). The validated path is
DuckDB + dbt + Streamlit, and the unvalidated paths are labelled as such
throughout the docs.

## Quickstart

Requires Python 3.11+.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    |    Unix: source .venv/bin/activate
pip install -r requirements.txt

# 1. Ingest every source into Bronze (network required, cached downloads reused)
python scripts/run_pipeline.py --source all --continue-on-error

# 2. Build and test the warehouse
python -m dbt.cli.main build --project-dir dbt_project --profiles-dir dbt_project

# 3. Export marts for reporting
python scripts/export_outputs.py

# 4. Dashboard
streamlit run dashboard/app.py
```

End-to-end with the CLI:

```bash
python scripts/run_pipeline.py --source all --with-dbt --with-forecast --with-analysis --with-exports
```

Tests:

```bash
pytest -q                     # unit + warehouse + dashboard smoke tests
pytest -q -m "not integration" # unit tests only (no warehouse needed)
```

## Repository layout

```
config/                source catalog and settings (single source of truth)
src/tech_jobs/         ingestion adapters, storage, text classification,
                       config, forecasting, statistics, observability
scripts/               pipeline CLI, observability CLI, exports, docs generator
dbt_project/           staging / intermediate / marts models, seeds, tests
dashboard/             Streamlit application (9 required visualisations, 9 tabs)
airflow/dags/          orchestration DAG
spark/                 optional PySpark + Delta scale-out job
tests/                 Pytest unit, warehouse and dashboard tests
docs/                  architecture, sources, methodology, audit, roadmap, report
```

## Data coverage

24 sources are catalogued: 15 validated, 1 validated with limits, 5 inaccessible
and 3 deliberately not used. Highlights:

| Source | Type | Use |
| --- | --- | --- |
| BLS OEWS 2025 | Official statistics | Employment and wages by SOC |
| BLS Employment Projections 2025-2035 | Official projection | Growth and openings |
| BLS CES / JOLTS | Official statistics | Information-sector employment and churn |
| O*NET 29.3 | Official occupational database | Tasks, skills, technology skills, emerging tasks |
| Eloundou et al. (2023) | Research estimate | GPT exposure (direct / complementary) |
| Felten et al. (2021) | Research estimate | AIOE exposure percentile |
| Remotive, Arbeitnow, Remote OK, Jobicy, Himalayas, HN Who is Hiring | Posting observations | Demand, skills, salaries (2019-2026) |
| World Bank, ILOSTAT | Macro statistics | Country context and FX |
| INEGI ENOE 2026 Q2 | Official survey microdata | Mexico employment and income |

Source-by-source owners, URLs, licenses and limitations:
[docs/DATA_SOURCES.md](docs/DATA_SOURCES.md).

## Analytical outputs

The Gold layer contains 7 dimensions, 10 facts and 23 analytics marts, plus a
backtested forecast table and two exposure-analysis tables (43 tables). The
dashboard exposes the nine required views: AI exposure ranking, market overview,
demand over time, salary comparison, skills evolution, automation vs augmentation
matrix, country comparison, occupation growth forecast, and emerging/declining
skills. Filters cover country, occupation, skill, industry and time period.

Methodology and formulas: [docs/ANALYTICAL_METHODOLOGY.md](docs/ANALYTICAL_METHODOLOGY.md).
Table and column definitions: [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md).

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Data sources](docs/DATA_SOURCES.md)
- [Data dictionary](docs/DATA_DICTIONARY.md)
- [Data observability](docs/DATA_OBSERVABILITY.md)
- [Incremental processing](docs/INCREMENTAL_PROCESSING.md)
- [Skills intelligence](docs/SKILLS_INTELLIGENCE.md)
- [Reproducible analytical reports](docs/reports/README.md)
- [Operations runbook](docs/OPERATIONS_RUNBOOK.md)
- [Analytical methodology](docs/ANALYTICAL_METHODOLOGY.md)
- [Engineering audit](docs/ENGINEERING_AUDIT.md)
- [Improvement roadmap](docs/IMPROVEMENT_ROADMAP.md)
- [Final assessment](docs/FINAL_ASSESSMENT.md)
- [Comparisons](docs/COMPARISONS.md)
- [Forecasts](docs/FORECASTS.md)
- [Executive report: The State of the Technology Job Market](docs/EXECUTIVE_REPORT.md)
- [Architecture decision records](docs/adr/README.md)

## Reproducibility notes

- Every Bronze write is an immutable batch directory plus an atomic `latest/`
  pointer and a manifest with row counts, schema hash and source URL.
- dbt models are deterministic SQL; the seeds pin all taxonomies and mappings.
- `data/` is gitignored: no downloaded microdata or full postings are committed.
  Rebuild with the ingestion CLI.
- The snapshot date for this build is 2026-12-04.
- Pipeline runs, dataset metrics and dbt quality results are recorded in the
  `observability` schema (`python scripts/obs.py status`). It is separate from
  the dbt-managed schemas, so a warehouse rebuild does not erase history.

## Limitations

The project prioritises honesty over coverage. Key limits: job postings are not a
representative sample; OEWS does not isolate data engineers, data analysts or ML
engineers; Felten AIOE is published on 2010 SOC codes (crosswalked); Mexico's
SINCO codes group software developers and analysts together; salary disclosure is
selective; and exposure indices are analytical constructs, not official
measurements. Details are in the methodology and audit documents.

## License

Code: MIT (see `LICENSE`). Data keeps the license of each source; see
[docs/DATA_SOURCES.md](docs/DATA_SOURCES.md).
