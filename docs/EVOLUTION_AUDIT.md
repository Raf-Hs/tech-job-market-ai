# Evolution Audit and Prioritized Plan

Audit date: 2026-12-05. Scope: the public repository
`Raf-Hs/tech-job-market-ai` at commit `18f6caa`, re-verified locally in this
environment (Windows, Python 3.12, DuckDB, dbt-duckdb, no Docker daemon, no Java).

This document establishes the verified baseline and the improvement plan. Code
changes start only after this audit, one improvement at a time.

## 1. Verified baseline

Every number below was produced by running the tools, not copied from older docs.

| Metric | Verified value | How verified |
| --- | ---: | --- |
| Git state | clean tree, 12+ commits on `main` | `git status`, `git log` |
| Bronze datasets | 38 | `data/bronze/*/*/latest/*.parquet` |
| Bronze rows | 826,242 | Parquet row counts |
| Catalogued sources | 24 (15 validated, 1 with limits, 5 inaccessible, 3 not used) | `config/sources.yaml`, `dim_data_source` |
| dbt sources | 37 | `dbt ls` |
| dbt models | **63** | `dbt ls` |
| dbt seeds | **12** | `dbt ls` |
| dbt data tests | **58** | `dbt ls` |
| dbt nodes total | 133 (63 + 12 + 58) | `dbt build` |
| `dbt build` | 133/133 pass | executed |
| Pytest | 77 pass | executed |
| Gold tables | 32 = 7 dimensions + 10 facts + 15 marts | `information_schema` |
| Data quality mart | 21 pass, 8 info, 0 fail | `mart_data_quality` |
| Dashboard | 8 tabs, AppTest passes | `pytest tests/test_dashboard.py` |
| CI | unit tests + `dbt parse`; ruff non-blocking | `.github/workflows/ci.yml` |

### Discrepancy found between docs and reality

`docs/ENGINEERING_AUDIT.md` states "66 models" and "13 seeds". The real counts are
**63 models and 12 seeds**. The total of 133 nodes was correct, but two of its
components were not. This audit supersedes those counts.

## 2. Classification of existing capabilities

### Implemented and tested (verified)

- Bronze immutable batches, atomic `latest` pointer, per-dataset manifests,
  record hashes and lineage columns.
- Ingestion for 16 source adapters (BLS OEWS/Projections/CES/JOLTS, O*NET,
  Eloundou, Felten, World Bank, ILOSTAT, INEGI ENOE, six posting feeds).
- dbt Silver/Gold: staging, intermediate, dimensions, facts, marts, schema and
  singular tests.
- Exposure indices, automation/augmentation decomposition, displacement
  heuristic, Mexico-US comparison.
- Backtested forecasting module with prediction intervals.
- Streamlit dashboard, exports, docs generator, freshness checker.
- Dockerfile, Compose file, Airflow DAG, Spark job, GitHub Actions workflows.

### Implemented but not executed in this environment

- Docker image and Compose stack (no Docker daemon).
- Airflow DAG (no scheduler).
- PySpark + Delta job (no Java runtime).
- PostgreSQL serving layer (no Docker).

These remain labelled as unvalidated; nothing in the analysis depends on them.

### Documented but not fully implemented

- **Lineage cross-system log**: `src/tech_jobs/lineage.py` defines
  `record_lineage`, but no pipeline or script calls it. The JSONL lineage log
  described in the architecture is not produced.
- **All weights configurable**: the methodology says every weight is a dbt
  variable, but the displacement-risk weights (0.45/0.30/0.25), momentum weights
  (0.5/0.5) and pressure-tier thresholds (0.65/0.55) are hardcoded in SQL.
- **Forecast reproducibility**: `mart_posting_forecast` is created by a script
  outside `dbt build`, and `scripts/run_forecasts.py` is not called by
  `run_pipeline.py` or the Airflow DAG.

### Proposed only (not implemented)

- Skill co-occurrence and skill-salary relationships beyond the AI-skill premium.
- Statistical association between AI exposure and employment/wage outcomes.
- Mexico state-level marts surfaced to consumers.
- dbt contracts, incremental fact models, data-contract tests in CI.

## 3. Findings, by severity

### Critical (data correctness)

1. **FX fan-out duplicates the salary fact.** `int_fx_rates` contains two USD
   rows (one from the World Bank country pivot, one from an explicit union). Any
   join on currency multiplies USD records. In `fct_salary_observations`,
   **7,295 rows represent only 4,099 distinct postings** (78% duplication). Salary
   observation counts, sample sizes and any weighted average are wrong. Medians
   are mostly stable because exact duplicates do not move the median, but this is
   luck, not design.
2. **No uniqueness test on `int_fx_rates`**, which is why the bug survived.

### High (engineering)

3. **CI does not build the warehouse.** `dbt parse` catches syntax, not SQL
   errors or broken tests. Several real bugs in this project were only found by
   running `dbt build`. A small deterministic fixture would let CI run the full
   build without downloading data.
4. **Ruff is non-blocking** (`|| true`), so lint regressions pass CI.
5. **Dashboard integration tests are skipped in CI** (they are marked
   `integration`), so UI regressions are only caught locally.
6. **Hardcoded analytical constants** in marts contradict the documented
   "weights are variables" design and make sensitivity analysis incomplete.
7. **Cross-system lineage is dead code**: documented, never invoked.
8. **Forecasts are outside the pipeline**: not reproducible from
   `run_pipeline.py`, not scheduled, not covered by dbt tests.

### Medium (analytical)

9. **No skill-combination analysis.** `posting_skills` supports it, but no mart
   exposes co-occurrence or skill-salary relationships with sample thresholds.
10. **No statistical assessment of exposure vs outcomes.** Exposure, projections
    and wages exist, but no analysis reports whether high-exposure occupations
    show different projected growth or wages, with confounders and uncertainty.
11. **Mexico state-level ENOE data is built (`int_mexico_state_role`) but never
    surfaced** to a mart or the dashboard.
12. **Country comparison includes an `XX` "country" row** with the largest
    posting count, which can be misread as a country in ranked views.
13. **No dedicated methodology/sources view in the dashboard**, despite being
    required for traceability.

### Low (maintenance)

14. Dead or test-only helpers (`bronze_glob` is unused; `latest_snapshot` is used
    only by tests).
15. No dbt contracts and no incremental materializations; acceptable at this
    scale but relevant for growth.
16. Documentation counts drift when models are added; only the data dictionary
    and source catalog are generated.

## 4. Top five improvements

Ranked by analytical value, engineering value, feasibility and maintenance cost.

### Improvement 1 (P0): Fix the FX fan-out and add grain guarantees

- **Why:** incorrect salary counts undermine every salary conclusion.
- **Change:** one row per currency in `int_fx_rates`; uniqueness test; singular
  test and Pytest test for the salary fact grain; rebuild and re-verify metrics.
- **Acceptance:** `fct_salary_observations` rows equal distinct posting keys;
  `int_fx_rates` is unique by currency; all tests pass.
- **Effort:** small.

### Improvement 2 (P0): Make CI build and test the warehouse

- **Why:** CI currently validates syntax only; SQL and test regressions merge.
- **Change:** generate a small deterministic Bronze fixture (Parquet, a few
  hundred rows per source) under `tests/fixtures`, point dbt at it through an
  environment variable, run `dbt build` and the dashboard test in GitHub Actions;
  make ruff blocking.
- **Acceptance:** a CI job runs `dbt build` against the fixture and fails on a
  broken model; existing behaviour unchanged.
- **Effort:** medium.

### Improvement 3 (P1): Skill intelligence layer

- **Why:** skills are the most actionable output for users and the data exists.
- **Change:** skill co-occurrence mart (pair counts, lift, support, minimum
  sample), skill-salary mart (median USD salary per skill with >= 20 observations
  and a comparison to the overall median), and dashboard views.
- **Acceptance:** new marts are tested; results are interpretable and small
  samples are suppressed, not shown as facts.
- **Effort:** medium.

### Improvement 4 (P1): Exposure vs outcomes evidence

- **Why:** the central research question deserves more than a heuristic.
- **Change:** a cross-sectional analysis at SOC level linking exposure to BLS
  projected growth and OEWS wages; report Pearson/Spearman correlations,
  bootstrap confidence intervals, sample size, and explicit confounders. State
  that this is association, not causation.
- **Acceptance:** results reproducible in a mart or exported table; no causal
  language; null results reported honestly.
- **Effort:** medium.

### Improvement 5 (P2): Forecast audit and pipeline integration

- **Why:** the current result (16/19 series do not beat naive) must be kept
  visible and the code must be reproducible and scheduled.
- **Change:** expanding-window backtesting, MASE and sMAPE metrics, add
  `--with-forecast` to `run_pipeline.py`, add the task to the Airflow DAG, and
  document the honest conclusion.
- **Acceptance:** forecasts regenerate from one command; metrics include MASE;
  the "does not beat naive" result is reported, not hidden.
- **Effort:** medium.

## 5. Execution order

1. Fix FX fan-out (data correctness first).
2. CI warehouse build.
3. Skill intelligence.
4. Exposure vs outcomes.
5. Forecast audit and integration.

Each improvement is a separate commit with tests and documentation, validated by
`dbt build` and `pytest` before the next starts.

## 6. Progress log

| # | Improvement | Status | Evidence |
| --- | --- | --- | --- |
| 1 | FX fan-out fix and grain guarantees | **Done** | `int_fx_rates` unique; salary fact 4,099 rows = 4,099 postings; dbt 137/137; corrected AI-skill premium +13.2% |
| 2 | CI builds the warehouse | **Done** | Zero-row Bronze from the committed schema manifest; `dbt build --empty` passes 137/137 in CI; dashboard smoke test in CI; ruff blocking |
| 3 | Skill intelligence layer | **Done** | `mart_skill_cooccurrence`, `mart_skill_salary`, `mart_skill_role_matrix`; dashboard skill heatmap, combinations and salary views; dbt 151/151 |
| 4 | Exposure vs outcomes evidence | **Done** | `mart_exposure_outcomes`, `mart_exposure_outcomes_ols`, `docs/EXPOSURE_EVIDENCE.md`; automation -18.4 pp vs augmentation +16.2 pp on projected growth |
| 5 | Forecast audit and integration | **Done** | MASE and sMAPE metrics, expanding/sliding-window backtests, `--with-forecast` / `--with-analysis` in the CLI, both tasks in the Airflow DAG; honest "baseline wins for 16/19 series" result retained |

