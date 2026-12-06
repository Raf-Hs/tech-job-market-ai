{{ config(
    materialized='incremental',
    unique_key='salary_observation_key',
    incremental_strategy='delete+insert',
    on_schema_change='append_new_columns'
) }}

-- Posting-level explicit salary observations, converted to USD with official
-- annual average exchange rates (World Bank PA.NUS.FCRF).
--
-- Plausibility bounds: annualised salaries below 5,000 USD or above 1,500,000
-- USD are flagged as implausible. Regex extraction from free text occasionally
-- mistakes a bare number range for a salary; these bounds keep such parse
-- errors out of medians without silently deleting the raw values.
--
-- Incremental: the last `incremental_lookback_months` are reprocessed so
-- late-arriving postings and corrected salaries are picked up. Older rows are
-- kept; use --full-refresh to rebuild them.

with base as (
    select
        s.posting_id as salary_observation_key,
        cast(s.posted_date as date) as date_key,
        s.country_code as country_key,
        s.role_id as role_key,
        s.source,
        s.posted_date,
        s.posted_month,
        s.company,
        s.annual_salary_min,
        s.annual_salary_max,
        round((s.annual_salary_min + s.annual_salary_max) / 2.0, 0) as annual_salary_midpoint,
        s.salary_currency,
        s.salary_period,
        s.salary_confidence,
        fx.lcu_per_usd
    from {{ ref('stg_postings') }} s
    left join {{ ref('int_fx_rates') }} fx on s.salary_currency = fx.currency
    where s.is_tech
      and s.annual_salary_min is not null
      and s.annual_salary_max is not null
      and s.posted_date is not null
{% if is_incremental() %}
      and (
          s.posted_month is null
          or s.posted_month >= (
              select coalesce(max(posted_month), timestamp '1900-01-01')
                     - interval '{{ var("incremental_lookback_months") }} month'
              from {{ this }}
          )
      )
{% endif %}
),
converted as (
    select
        *,
        case when lcu_per_usd > 0 then round(annual_salary_min / lcu_per_usd) end as annual_salary_min_usd,
        case when lcu_per_usd > 0 then round(annual_salary_max / lcu_per_usd) end as annual_salary_max_usd,
        case when lcu_per_usd > 0 then round(annual_salary_midpoint / lcu_per_usd) end as annual_salary_midpoint_usd
    from base
)
select
    *,
    coalesce(
        lcu_per_usd > 0
        and annual_salary_midpoint_usd >= {{ var('salary_min_usd') }}
        and annual_salary_midpoint_usd <= {{ var('salary_max_usd') }}
    , false) as is_plausible
from converted
