{{ config(materialized='view') }}

select
    cve_ent,
    sinco_code,
    cast(employed as double) as employed,
    cast(income_observed as double) as income_observed,
    cast(monthly_income_mean_mxn as double) as monthly_income_mean_mxn,
    cast(monthly_income_median_mxn as double) as monthly_income_median_mxn,
    cast(monthly_income_p25_mxn as double) as monthly_income_p25_mxn,
    cast(monthly_income_p75_mxn as double) as monthly_income_p75_mxn,
    cast(sample_persons as integer) as sample_persons,
    period,
    _ingested_at,
    _batch_id
from {{ source('bronze', 'enoe_state_summary') }}
where sinco_code is not null
