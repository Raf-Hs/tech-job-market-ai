{{ config(materialized='table') }}

-- Industry wage index from CES average hourly earnings.
-- Each series is indexed to its first observed month = 100 so different
-- industries are comparable over time.

with wages as (
    select
        series_key,
        industry_name,
        period_date,
        value
    from {{ ref('fct_labor_market_monthly') }}
    where measure = 'wages' and value is not null
),
base as (
    select
        series_key,
        first_value(value) over (partition by series_key order by period_date) as base_value
    from wages
    qualify row_number() over (partition by series_key order by period_date) = 1
),
indexed as (
    select
        w.series_key,
        w.industry_name,
        w.period_date,
        w.value as hourly_earnings_usd,
        round(w.value * 100.0 / nullif(b.base_value, 0), 2) as wage_index,
        lag(w.value, 12) over (partition by w.series_key order by w.period_date) as value_12m_ago
    from wages w
    left join base b using (series_key)
)
select
    series_key,
    industry_name,
    period_date,
    hourly_earnings_usd,
    wage_index,
    round(hourly_earnings_usd * 1.0 / nullif(value_12m_ago, 0) - 1, 4) as yoy_change
from indexed
