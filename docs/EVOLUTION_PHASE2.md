# Evolution Phase 2: Audit, Prioritization and Design

Date: 2026-12-05. Starting point: `main` at `3503e57`, working tree clean.

This document establishes the Phase 2 baseline, evaluates the five requested
initiatives and defines the design of the one selected for implementation.
Nothing is changed in code until this plan is complete.

## 1. Verified baseline

Measured in this environment, not copied from previous documents.

| Metric | Verified |
| --- | ---: |
| dbt models | 66 |
| dbt seeds | 12 |
| dbt data tests | 73 |
| dbt sources | 37 |
| dbt nodes (`dbt build`) | 151/151 pass |
| Pytest tests | 93 pass |
| Ruff | pass |
| Gold tables | 37 |
| Catalogued sources | 24 |
| Dashboard | 8 tabs, AppTest passes |
| CI | ruff blocking, unit tests, `dbt build --empty`, dashboard smoke test |

The platform is validated locally. Docker, Airflow and Spark remain
**implemented but not executed** in this environment and stay labelled as such.

## 2. Overlap with the existing roadmap

`docs/IMPROVEMENT_ROADMAP.md` already lists several of the requested items:

- P0: source contract tests, secrets, CI with a data fixture (partly done).
- P1: weight sensitivity, uncertainty, salary disclosure model.
- P2: incremental dbt models, SCD2 snapshots, data contracts, observability,
  OpenLineage.
- P3: cloud and scale.

Phase 2 therefore consolidates that roadmap rather than duplicating it.

## 3. Evaluation of the five initiatives

Scores are 1-5 (5 = best). Maintenance cost is scored as ease of maintenance
(5 = cheap to maintain).

| Initiative | Business value | Engineering value | Feasibility | Ease of maintenance | Risk | Decision |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 1. Incremental processing | 4 | 5 | 3 | 3 | Medium: subtle late-arrival and idempotency bugs | Next after contracts |
| 2. Data contracts and quality | 5 | 5 | 5 | 4 | Low | **Selected** |
| 3. SCD Type 2 | 2 | 3 | 3 | 3 | Low, but adds no analytical value today | Deferred with justification |
| 4. Data observability | 4 | 4 | 4 | 3 | Low-medium | After contracts |
| 5. Posting quality | 5 | 3 | 4 | 3 | Low | Next analytical step |

### Why contracts first

Contracts are the foundation the other initiatives depend on. Incremental loads
without declared grains and types hide reconciliation bugs; observability without
contracts monitors undefined expectations; SCD2 needs stable keys. Contracts are
also cheap to maintain, are already enforced by `dbt build` in CI, and directly
protect the most critical models.

### Why SCD2 is deferred

The dimensions that could change (role taxonomy, SOC mappings, skills) are
versioned seeds with **no historical versions available**. A snapshot started
today would only record future edits, and the facts are current snapshots, so a
historical join would add columns without adding evidence. This matches the
instruction "do not introduce SCD2 where historical versioning adds no
analytical value". It is revisited when taxonomy history exists.

## 4. Initiative 2 design: data contracts and quality

### 4.1 Reusable mechanisms

| Mechanism | Purpose |
| --- | --- |
| `between_bounds` (existing) | Bounded indices |
| `null_share_below` (new) | Null thresholds instead of all-or-nothing not-null |
| `unique_combination_of_columns` (new) | Composite grain validation |
| `relationships` (built-in) | Referential integrity, null child keys excluded |
| `accepted_values` (built-in) | Controlled vocabularies, `severity: warn` where values may evolve |
| Singular tests | Cross-table reconciliation and semantic rules |

### 4.2 Severity policy

- **Critical (default `severity: error`)**: primary keys, grain uniqueness,
  referential integrity, contract enforcement, bounded indices on published
  marts. The pipeline must fail.
- **Warning (`severity: warn`)**: null-share thresholds, controlled vocabularies
  that can legitimately gain values (for example a new posting source), coverage
  checks. The pipeline continues and the warning is recorded.
- **Informational**: observations recorded in `mart_data_quality` with status
  `info` (for example salary disclosure rate). They never fail a run.

No test silently drops rows: singular tests only select violations, and the
models keep every source record.

### 4.3 Contracted models

Contracts are enforced (`contract: enforced: true`) on models that are
consumed, joined or quoted elsewhere:

| Model | Why |
| --- | --- |
| `int_fx_rates` | Joined into every salary conversion |
| `fct_job_postings` | Atomic posting grain for all posting marts |
| `fct_salary_observations` | Source of every salary conclusion |
| `fct_occupation_employment` | Official employment and projections |
| `mart_role_ai_exposure` | Headline AI exposure outputs |
| `dim_role` | Analytical role dimension |

Each contract declares every column with an explicit type. Column order in the
model must match the contract.

### 4.4 Tests per critical model

- `fct_job_postings`: unique key, not-null keys, relationships to
  `dim_data_source`, `dim_country`, `dim_role`, null-share on `posted_month`,
  non-negative salary bounds.
- `fct_salary_observations`: unique key, relationships to `dim_role` and
  `dim_country`, null-share on USD midpoint, plausibility flag consistency.
- `int_fx_rates`: unique currency, positive rate.
- `mart_role_ai_exposure`: unique role, relationships to `dim_role`, bounded
  indices, null-share zero, accepted bands (warn).
- `fct_occupation_employment`: unique occupation, not-null OEWS employment,
  projection coverage threshold (warn).
- `dim_role`: unique role, accepted measurement values.

### 4.5 Cross-table reconciliation

1. Role demand fact reconciles exactly with the posting fact for technology
   postings with a role and a month.
2. Every salary observation belongs to an existing posting.
3. Role official employment equals the OEWS sum over primary-owned technology
   SOCs (no double counting, no loss).

### 4.6 Documentation and regression protection

- New `docs/DATA_CONTRACTS.md`.
- A Pytest test reads `target/manifest.json` and asserts the six contracts are
  still enforced and fully typed, so a contract cannot be silently removed.
- `CHANGELOG.md` and `ARCHITECTURE.md` updated.
- The existing CI empty-source build already exercises contract enforcement.

## 5. Acceptance criteria

- [x] Six contracts enforced and passing.
- [x] New generic tests and reconciliation tests passing.
- [x] `dbt build` green and `dbt build --empty` green.
- [x] Pytest green, including the manifest contract test.
- [x] Ruff green.
- [x] Documentation updated.
- [x] One logical commit per change group.

## 6. Result

Initiative 2 is implemented: 6 enforced contracts, 2 new generic tests, 3
reconciliation tests, 1 semantic salary test, and a manifest regression test.
`dbt build` passes 199/199 nodes, `dbt build --empty` passes 199/199, and the
Pytest suite covers the contract guarantees. Details in
[DATA_CONTRACTS.md](DATA_CONTRACTS.md).

Initiative 5 is implemented next: canonical posting identity, cross-source
duplicate detection, a measured source quality scorecard and country-source
coverage. After it, `dbt build` passes 219/219 nodes. Details in
[JOB_POSTING_QUALITY.md](JOB_POSTING_QUALITY.md).

## 7. Initiative progress

| Initiative | Status |
| --- | --- |
| 2. Data contracts and quality | **Done** |
| 5. Posting quality | **Done** |
| 4. Data observability | **Done** -- see [DATA_OBSERVABILITY.md](DATA_OBSERVABILITY.md) |
| 1. Incremental processing | Proposed |
| 3. SCD2 | Deferred until taxonomy history exists |

Remaining, in order: incremental fact models with reconciliation (Initiative 1),
and SCD2 only when taxonomy history exists (Initiative 3).
