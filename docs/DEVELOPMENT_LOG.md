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
