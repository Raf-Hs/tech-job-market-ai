# Autonomous Development Roadmap

Living backlog for continuous development. Every item records its priority,
expected value, dependencies, status, validation requirements and completion
evidence. Completed items stay for traceability.

Priorities: **A** historical labour intelligence, **B** advanced skills
intelligence, **C** analytical reproducibility, **D** engineering, **E**
operational infrastructure.

| # | Item | Priority | Expected value | Dependencies | Status | Validation | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Source-adjusted skill momentum | B | Distinguishes real skill trends from source-mix changes | Posting history | **Done** | dbt + warehouse tests | `mart_skill_momentum`, `SKILLS_INTELLIGENCE.md` |
| 2 | Skill-pair trends by year | B | Shows stack evolution and AI clusters | #1 | **Done** | dbt + pair consistency test | `mart_skill_pair_trends` |
| 3 | Skill-role shifts | B | Shows diffusion of skills across roles | #1 | **Done** | shares sum to 1 | `mart_skill_role_shift` |
| 4 | Reproducible analytical reports | C | Every headline finding independently reproducible | Warehouse | **Done** | Report regeneration test | `scripts/analytics.py`, `docs/reports/` |
| 5 | dbt deprecation cleanup (`arguments:` property) | D | Removes 12 deprecation warnings, future-proofs YAML | dbt 1.12 | Planned | `dbt build` warning-free | -- |
| 6 | Estimated vs observed employment gap | A | Compares posting-based demand with official employment | #4 | **Done** | Share consistency tests | `mart_role_demand_vs_employment`, `COMPARISONS.md` |
| 7 | Surface Mexico state-level ENOE marts | A | Uses already-built `int_mexico_state_role` | Mexico data | Planned | New mart + dashboard | -- |
| 8 | Methodology and sources tab in dashboard | C | Traceability in the product | #4 | Planned | AppTest | -- |
| 9 | Laspeyres source-adjusted posting index | A | Quantifies source-composition bias in posting trends | Posting history | Planned | Backtest vs raw index | -- |
| 10 | Salary distribution change by year | A | Beyond medians: dispersion and percentiles | Sample thresholds | Planned | Min sample tests | -- |
| 11 | Docker/Airflow/Spark execution | E | Operational evidence | Docker + Java environment | **Blocked** | Compose + DAG + Spark run | Documented blocker in `EVOLUTION_PHASE3.md` |
| 12 | SCD2 for taxonomies | D | Historical dimension joins | Real taxonomy versions | **Deferred** | -- | No historical versions exist |
| 13 | Incremental models beyond the two facts | D | Scale headroom | Measured benefit | **Deferred** | -- | No measured benefit at current scale |
| 14 | World Bank human-capital expansion and tech-readiness comparison | A | Adds country context from official indicators | World Bank API | **Done** | Latest-year and bound tests | `mart_country_indicator_context`, `mart_country_tech_readiness` |
| 15 | O*NET abilities, knowledge and interests | A | Richer occupational profile; new exposure correlates | Cached O*NET ZIP | **Done** | Bounded-feature tests | `int_onet_ability_profile`, `dim_occupation`, `EXPOSURE_EVIDENCE.md` |

## Rules

- One item at a time; each ends with tests, documentation, a commit and a push.
- Never claim a runtime validation that was not executed.
- Prefer small, coherent changes over large batches.
- Do not repeat a completed item.
