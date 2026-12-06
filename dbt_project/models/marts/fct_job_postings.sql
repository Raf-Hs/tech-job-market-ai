{{ config(materialized='table') }}

{{ config(
    materialized='incremental',
    unique_key='posting_key',
    incremental_strategy='delete+insert',
    on_schema_change='append_new_columns'
) }}

-- Posting-level fact: one row per distinct posting across all collected
-- sources. This is the atomic grain behind fct_role_demand and fct_skill_demand.
-- Salary fields are the raw annualised values; fct_salary_observations adds the
-- USD conversion and the plausibility flag.
--
-- Incremental: only the last `incremental_lookback_months` of postings are
-- reprocessed, plus rows with no month. Existing older rows are kept. A posting
-- that arrives with a date older than the lookback needs `--full-refresh`, and
-- the cross-table reconciliation test fails if the fact drifts from the source.

select
    p.posting_id as posting_key,
    p.posting_id,
    cast(p.posted_date as date) as date_key,
    p.country_code as country_key,
    p.role_id as role_key,
    case when p.source = 'hackernews' then 'hackernews_whoishiring'
         else p.source end as source_key,
    p.source,
    p.posted_month,
    p.is_tech,
    p.is_remote,
    p.title,
    p.company,
    p.description_chars,
    p.salary_raw,
    p.salary_currency,
    p.salary_period,
    p.salary_period_assumed,
    p.salary_confidence,
    p.annual_salary_min,
    p.annual_salary_max
from {{ ref('stg_postings') }} p
where p.posting_id is not null
{% if is_incremental() %}
  and (
      p.posted_month is null
      or p.posted_month >= (
          select coalesce(max(posted_month), timestamp '1900-01-01')
                 - interval '{{ var("incremental_lookback_months") }} month'
          from {{ this }}
      )
  )
{% endif %}
