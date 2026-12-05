{{ config(materialized='table') }}

select
    'MX' as country_key,
    role_id as role_key,
    period,
    is_tech,
    sinco_code_count,
    employed,
    weighted_median_income_mxn,
    weighted_mean_income_mxn,
    min_sinco_median_income_mxn,
    max_sinco_median_income_mxn,
    sample_persons
from {{ ref('int_mexico_role') }}
