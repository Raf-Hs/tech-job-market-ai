# Development Log

One entry per completed development cycle.

## 2026-12-07 -- Cycle 1: source-adjusted skills intelligence

- **Commit:** `6aa0587` (code) plus the documentation commit that adds this log.
- **Objective:** expand skills intelligence while controlling for source
  composition, which the audit identified as a bias risk.
- **Files:** `dbt_project/models/marts/mart_skill_momentum.sql`,
  `mart_skill_pair_trends.sql`, `mart_skill_role_shift.sql`,
  `dbt_project/models/marts/_marts_schema.yml`, `dbt_project/dbt_project.yml`,
  `tests/test_warehouse.py`, `dashboard/app.py`, `docs/SKILLS_INTELLIGENCE.md`,
  `scripts/generate_docs.py`, `docs/DATA_DICTIONARY.md`, `README.md`,
  `CHANGELOG.md`, `CONTRIBUTING.md`, `docs/ENGINEERING_AUDIT.md`,
  `docs/FINAL_ASSESSMENT.md`.
- **Tests executed:**
  - `dbt build`: **232/232 pass** (73 models, 12 seeds, 147 data tests).
  - `pytest -q`: **138 pass**.
  - `ruff check`: clean.
- **Results:** three new marts (521 momentum rows, 3,197 pair-year rows, 4,285
  skill-role-year rows). In 2025, AI agents rose from 1.5% to 8.6% penetration,
  BigQuery +253%, model evaluation +179%; Java fell 23%, deep learning 26%,
  Snowflake 32%. Generative-AI mentions in ML/AI engineering fell from 85.7%
  (2022) to 27.3% (2025) of that skill's postings, i.e. diffusion to other roles.
- **Remaining issues:** Hacker News remains the only source with enough history;
  mentions are not proficiency; individual rare-skill shifts are illustrative.
- **Next task:** reproducible analytical reports (roadmap item 4).

## 2026-12-07 -- Cycle 2: reproducible analytical reports

- **Commit:** `87a8580` (code) plus the documentation commit that adds this log.
- **Objective:** make every headline finding independently reproducible (Priority C).
- **Files:** `scripts/analytics.py`, `tests/test_analytics.py`, `docs/reports/*.md`, `Makefile`, `README.md`, `CHANGELOG.md`.
- **Tests executed:** `pytest -q` -> **144 pass**; `ruff check` -> clean.
- **Results:** eight reports generated (role exposure, automation vs augmentation, country comparison, Mexico vs US, salary benchmarks, skill momentum, skill pairs, exposure outcomes), each with question, metric definition, source datasets, transformation models, filters, period, methodology, results, sample size, limitations and a reproduction command.
- **Remaining issues:** reports are regenerated on demand and can go stale after a warehouse rebuild; the committed copies state their generation timestamp.
- **Next task:** dbt deprecation cleanup (roadmap item 5).

## 2026-12-07 -- Cycle 3: posting demand versus official employment

- **Commit:** `9754acf` (code) plus the documentation commit that adds this log.
- **Objective:** compare posting-based demand with official employment shares (Priority A).
- **Files:** `dbt_project/models/marts/mart_role_demand_vs_employment.sql`, `_marts_schema.yml`, `tests/test_warehouse.py`, `dashboard/app.py`, `scripts/generate_docs.py`, `docs/COMPARISONS.md`, `CHANGELOG.md`.
- **Tests executed:** `dbt build` -> **237/237 pass**; `pytest -q` -> **145 pass**; `ruff` -> clean.
- **Results:** demand concentration is highest for other computer (3.39), cybersecurity (1.86), data engineering (1.72) and lowest for IT support (0.07) and systems analysis (0.00). ML/AI engineering has 11.3% of postings but no official SOC denominator.
- **Remaining issues:** posting shares are sample-biased; data science's SOC includes statisticians and OR analysts.
- **Next task:** dbt deprecation cleanup (roadmap item 5).

## 2026-12-09 -- Cycle 4: World Bank human capital and technology readiness

- **Commit:** `bf76ffb` (code) plus the documentation commit that adds this log.
- **Objective:** add another official dataset and compare countries on technology capacity (Priority A).
- **Files:** `src/tech_jobs/ingestion/worldbank.py`, `dbt_project/models/marts/mart_country_indicator_context.sql`, `mart_country_tech_readiness.sql`, `_marts_schema.yml`, `tests/test_warehouse.py`, `dashboard/app.py`, `scripts/generate_docs.py`, `docs/COMPARISONS.md`, `CHANGELOG.md`.
- **Tests executed:** `dbt build` -> **246/246 pass**; `pytest -q` -> **148 pass**; `ruff` -> clean.
- **Results:** World Bank Bronze grew to 1,920 indicator rows across 20 indicators. Readiness score: UK 0.767, US 0.733, Germany 0.667, Canada 0.500, Mexico 0.233, India 0.100. The US leads on R&D (3.45% of GDP) but Mexico has 438 researchers per million vs 4,937 in the US.
- **Remaining issues:** the composite is an equal-weight heuristic over six countries; indicators are context, not AI-impact measures.
- **Next task:** O*NET abilities/knowledge/interests expansion for richer occupational features.

## 2026-12-09 -- Cycle 5: O*NET abilities, knowledge and interests

- **Commit:** `d2da5b9` (code) plus the documentation commit that adds this log.
- **Objective:** enrich occupational profiles with three more official O*NET domains (Priority A).
- **Files:** `src/tech_jobs/ingestion/onet.py`, `stg_onet_abilities.sql`, `stg_onet_knowledge.sql`, `stg_onet_interests.sql`, `_sources.yml`, `int_onet_ability_profile.sql`, `_intermediate_schema.yml`, `dim_occupation.sql`, `scripts/run_exposure_analysis.py`, `tests/test_warehouse.py`.
- **Tests executed:** `dbt build` -> **255/255 pass**; `pytest -q` -> **149 pass**; `ruff` -> clean.
- **Results:** O*NET Bronze grew to 734,479 rows over 13 datasets. New correlations: exposure vs investigative interest 0.507, exposure vs technical knowledge 0.400, automation vs conventional interest 0.604, wage vs analytical ability 0.768.
- **Remaining issues:** all measures derive from O*NET, so the correlations share survey structure (circularity documented in EXPOSURE_EVIDENCE.md).
- **Next task:** dbt deprecation cleanup (roadmap item 5).
