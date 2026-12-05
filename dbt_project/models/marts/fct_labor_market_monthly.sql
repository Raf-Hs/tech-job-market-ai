{{ config(materialized='table') }}

select
    cast(period_date as date) as date_key,
    series_id as series_key,
    source_dataset,
    measure,
    'CES:' || industry_code as industry_key,
    industry_code,
    industry_name,
    seasonal_adjustment,
    cast(year as integer) as year,
    period,
    cast(period_month as integer) as period_month,
    cast(period_date as date) as period_date,
    cast(value as double) as value,
    unit,
    footnotes
from {{ ref('stg_bls_timeseries') }}
where period_date is not null
  and industry_code is not null
  and value is not null
