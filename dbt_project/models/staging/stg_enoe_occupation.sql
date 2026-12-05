{{ config(materialized='view') }}

select
    sinco_code,
    sinco_title,
    cast(employed as double) as employed,
    cast(income_observed as double) as income_observed,
    cast(monthly_income_mean_mxn as double) as monthly_income_mean_mxn,
    cast(monthly_income_median_mxn as double) as monthly_income_median_mxn,
    cast(monthly_income_p25_mxn as double) as monthly_income_p25_mxn,
    cast(monthly_income_p75_mxn as double) as monthly_income_p75_mxn,
    cast(sample_persons as integer) as sample_persons,
    cast(employment_share as double) as employment_share,
    period,
    source_sha256,
    _ingested_at,
    _batch_id
from {{ source('bronze', 'enoe_occupation_summary') }}
where sinco_code is not null
