# Incremental Processing

> Implemented and measured on the 2026-12-06 snapshot. Only two dbt models are
> incremental; everything else stays a view or table for documented reasons.

## 1. What was already incremental

- **Bronze ingestion.** Each source run writes an immutable batch, updates the
  per-dataset manifest and atomically swaps the `latest` pointer. Downloads are
  cached (`--force` re-downloads). This is incremental at the snapshot level.
- **Lineage and manifests.** Append-only records, with per-dataset history.
- **Observability.** Idempotent upserts keyed by run, dataset and batch.

## 2. What was evaluated for dbt

| Model | Rows (approx.) | Materialization | Decision |
| --- | ---: | --- | --- |
| `stg_*` | views | view | Kept as views: cheap, always current |
| `int_onet_soc_features`, `int_occupation_exposure`, `int_role_*` | 10-900 | table | Too small to justify incremental complexity |
| `int_role_demand`, `int_skill_demand` | 4k-51k | table | Rebuild is fast; aggregate grain is composite |
| `fct_job_postings` | 51,305 | **incremental** | Largest atomic fact; single unique key; append-oriented |
| `fct_salary_observations` | 4,099 | **incremental** | Largest derived fact with a single key; expensive FX join |
| Other facts and marts | < 20k | table | Rebuild is cheap and marts must reflect the current warehouse |
| `dim_*` | 7-1,104 | table | Dimensions are small; history is a SCD2 question, not incremental |

The rule applied: incremental only when the model has a stable single-column key,
a meaningful write cost and an append-oriented source. No mart was made
incremental because marts must always reflect the latest facts.

## 3. How the incremental facts work

```sql
{{ config(
    materialized='incremental',
    unique_key='posting_key',
    incremental_strategy='delete+insert',
    on_schema_change='append_new_columns'
) }}
```

```sql
{% if is_incremental() %}
  and posted_month >= (
      select coalesce(max(posted_month), timestamp '1900-01-01')
             - interval '24 month'
      from {{ this }}
  )
{% endif %}
```

- **Deterministic record id:** `posting_key` / `salary_observation_key`.
- **Idempotent:** `delete+insert` on the key; running twice gives the same rows.
- **Late arriving:** the 24-month lookback (`incremental_lookback_months`) is
  reprocessed every run, plus rows with no month.
- **Schema changes:** `append_new_columns` (contracts forbid silent type changes).
- **Full refresh:** `--full-refresh` rebuilds from the source.

## 4. Measured results

Command: `python scripts/verify_incremental.py` (temporary copy of the warehouse).

| Check | Result |
| --- | --- |
| Incremental vs full refresh, exact row comparison | **0 differences** (`fct_job_postings`, `fct_salary_observations`) |
| Idempotency (second incremental run) | Counts identical (51,305 and 4,099) |
| Late arrival, recent month deleted then rerun | **restored** (2,619 postings, 200 salary rows) |
| Late arrival, month older than lookback | **not restored** (0), by design; full refresh restores it |
| Full refresh counts | 51,305 and 4,099 |

### Performance (single machine, DuckDB)

| Run | `fct_job_postings` | `fct_salary_observations` |
| --- | ---: | ---: |
| Full table rebuild (before) | 1.62s | 1.27s |
| Incremental (first) | 0.75s | 0.67s |
| Incremental (steady state) | 1.81s | 1.59s |

**No consistent speedup at this scale.** The source snapshot is still scanned in
full because there is no change-data-capture feed; the saving is in the write,
which is negligible for 51k rows. The incremental materialization is justified by
operational semantics (idempotent upserts, lookback for late arrivals, scale
headroom), not by measured runtime. If it ever stops earning that complexity, it
should be reverted.

## 5. Full refresh and backfill

```bash
# Rebuild the incremental facts from the current Bronze snapshot
python -m dbt.cli.main build --project-dir dbt_project --profiles-dir dbt_project \
    --select fct_job_postings fct_salary_observations --full-refresh

# Re-download sources before the rebuild
python scripts/run_pipeline.py --source all --force
```

## 6. Verification

```bash
python scripts/verify_incremental.py            # full check, ~1-2 minutes
python scripts/verify_incremental.py --models fct_job_postings
RUN_INCREMENTAL_VERIFICATION=1 pytest -q tests/test_incremental.py
```

`tests/test_incremental.py` also guards the decision: only the two justified
models may be incremental, with the expected keys, strategy and lookback.

## 7. Limitations

- **Lookback window.** Corrections or late postings older than 24 months are not
  reprocessed; they require a full refresh. The cross-table reconciliation test
  detects drift from the source.
- **Full source scan.** Without CDC or ingestion watermarks, incremental saves
  writes, not reads.
- **Mutable source snapshots.** Feeds that rotate out old postings would make an
  incremental archive diverge from the source; `--full-refresh` resets it.
- **Downstream marts are full rebuilds.** Incremental facts do not make the
  warehouse build incremental end to end.
- **No automatic snapshot-change detection.** A large source change is caught by
  tests and observability, not by an automatic fallback.
