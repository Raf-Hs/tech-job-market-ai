{{ config(materialized='table') }}

with crosswalk as (
    select sinco_code, role_id, is_tech
    from {{ ref('mexico_sinco_crosswalk') }}
),
enoe as (
    select *
    from {{ ref('stg_enoe_occupation') }}
),
joined as (
    select
        c.role_id,
        c.is_tech,
        e.sinco_code,
        e.sinco_title,
        e.period,
        e.employed,
        e.monthly_income_median_mxn,
        e.monthly_income_mean_mxn,
        e.monthly_income_p25_mxn,
        e.monthly_income_p75_mxn,
        e.sample_persons
    from crosswalk c
    inner join enoe e on c.sinco_code = e.sinco_code
)
select
    role_id,
    is_tech,
    period,
    count(distinct sinco_code) as sinco_code_count,
    sum(employed) as employed,
    round(
        sum(employed * monthly_income_median_mxn) / nullif(sum(case when monthly_income_median_mxn is not null then employed end), 0)
    , 0) as weighted_median_income_mxn,
    round(
        sum(employed * monthly_income_mean_mxn) / nullif(sum(case when monthly_income_mean_mxn is not null then employed end), 0)
    , 0) as weighted_mean_income_mxn,
    round(min(monthly_income_median_mxn), 0) as min_sinco_median_income_mxn,
    round(max(monthly_income_median_mxn), 0) as max_sinco_median_income_mxn,
    sum(sample_persons) as sample_persons
from joined
group by 1, 2, 3
