# Data Contracts

> Implemented with dbt contracts (enforced), dbt generic tests and singular
> reconciliation tests. Verified with `dbt build` and `dbt build --empty`.

## 1. Why contracts

Tests check values; contracts check **structure**. A contract declares the exact
column names, order and types a model must return, so a renamed column, a changed
type or a dropped field fails the build instead of silently breaking a consumer.

Contracts are applied only to models that are consumed, joined or quoted. Views
and exploratory models stay unconstrained to avoid maintenance overhead.

## 2. Contracted models

| Model | Layer | Why it is contracted |
| --- | --- | --- |
| `int_fx_rates` | Silver | Joined into every salary conversion; a duplicated or missing currency corrupts facts |
| `fct_job_postings` | Gold fact | Atomic posting grain for all posting marts |
| `fct_salary_observations` | Gold fact | Source of every salary conclusion |
| `fct_occupation_employment` | Gold fact | Official employment and projections |
| `mart_role_ai_exposure` | Gold mart | Headline AI exposure outputs |
| `dim_role` | Gold dimension | Analytical role dimension used by many joins |

Each contract lives in `dbt_project/models/marts/contracts/` (or
`_intermediate_schema.yml` for `int_fx_rates`) and declares a `data_type` for
every column.

## 3. Reusable validation mechanisms

| Mechanism | File | Purpose |
| --- | --- | --- |
| `between_bounds(lower, upper)` | `macros/tests/between_bounds.sql` | Bounded indices |
| `null_share_below(max_share)` | `macros/tests/null_share_below.sql` | Null thresholds with diagnostics |
| `unique_combination_of_columns(combination_of_columns)` | `macros/tests/unique_combination_of_columns.sql` | Composite grains |
| `relationships` | dbt built-in | Referential integrity (null child keys excluded) |
| `accepted_values` | dbt built-in | Controlled vocabularies |
| Singular reconciliation tests | `dbt_project/tests/` | Cross-table arithmetic and semantic rules |

## 4. Severity policy

| Severity | When | Effect |
| --- | --- | --- |
| **Critical** (`severity: error`, default) | Primary keys, grain uniqueness, referential integrity, contracts, bounded published indices, reconciliation | Pipeline fails |
| **Warning** (`severity: warn`) | Null-share thresholds, vocabularies that can gain values (new source, new bracket), projection coverage | Pipeline continues and reports |
| **Informational** (`mart_data_quality` status `info`) | Sampling and disclosure observations, freshness timestamps | Never fails a run |

No test deletes or filters source records: tests only select violations, and the
models keep every record they receive.

## 5. Tests per critical model

### `fct_job_postings`
- Unique and not-null `posting_key`.
- Foreign keys to `dim_date`, `dim_country`, `dim_role` and `dim_data_source`.
- `posted_month` null share below 5% (warning).
- Salary bounds: non-negative and `max >= min` (singular test).

### `fct_salary_observations`
- Not-null surrogate key, unique via `assert_salary_observation_unique`.
- Foreign keys to `dim_date`, `dim_country` and `dim_role`.
- Not-null currency, exchange rate and min/max salary.
- USD midpoint null share below 5% (warning).
- `salary_period` accepted values (warning).
- Subset of postings (`assert_salary_subset_of_postings`).

### `int_fx_rates`
- Unique currency, not-null rate, rate in a plausible positive range.

### `mart_role_ai_exposure`
- Unique role with a foreign key to `dim_role`.
- Exposure indices in [0, 1]; overall exposure null share 0.
- Exposure band and pressure tier accepted values (warning).

### `fct_occupation_employment`
- Unique occupation, not-null OEWS employment.
- Median wage null share below 2% (warning).
- Projection coverage: change null share below 35% (warning).

### `dim_role`
- Unique role key and id.
- `official_measurement` in a controlled vocabulary.

## 6. Cross-table reconciliation

| Test | Invariant |
| --- | --- |
| `assert_posting_fact_reconciles` | `fct_role_demand` equals grouped `fct_job_postings` for tech postings with a role and month |
| `assert_salary_subset_of_postings` | Every salary observation belongs to a posting |
| `assert_role_employment_reconciles` | Role employment equals OEWS employment of primary-owned tech SOCs (no double counting or loss) |

## 7. Current results

- `dbt build`: **219/219** nodes pass (contracts, schema tests, singular tests).
- `dbt build --empty` with zero-row Bronze sources: **219/219** pass.
- Contract regression test (`tests/test_contracts.py`): six contracts enforced,
  every column typed, critical tests present.

## 8. Limitations

- Contracts cover six models, not the whole project. Adding one is a deliberate
  decision, not a default.
- Contract type checks catch structural drift, not semantic drift (a column that
  keeps its type but changes meaning).
- Severity `warn` tests can be ignored if nobody reviews warnings; the CI log and
  `mart_data_quality` are the current review surface.
- Airflow/Docker alerting is still unvalidated in this environment.
