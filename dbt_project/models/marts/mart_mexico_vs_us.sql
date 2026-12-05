{{ config(materialized='table') }}

with roles as (
    select * from {{ ref('dim_role') }} where is_tech
),
us as (
    select
        role_id,
        official_employment_2025 as us_employment,
        official_median_wage_usd as us_median_wage_usd,
        projected_employment_2035 as us_projected_employment_2035,
        projected_change_pct as us_projected_change_pct
    from roles
),
mx as (
    select
        role_key as role_id,
        employed as mx_employment,
        weighted_median_income_mxn as mx_median_income_mxn
    from {{ ref('fct_mexico_employment') }}
    where period = (select max(period) from {{ ref('fct_mexico_employment') }})
),
fx as (
    select lcu_per_usd from {{ ref('int_fx_rates') }} where currency = 'MXN'
),
combined as (
    select
        r.role_id,
        r.role_name,
        r.role_family,
        r.is_derived,
        r.overall_exposure_index,
        r.automation_index,
        r.augmentation_index,
        us.us_employment,
        us.us_median_wage_usd,
        us.us_projected_employment_2035,
        us.us_projected_change_pct,
        mx.mx_employment,
        mx.mx_median_income_mxn,
        round(mx.mx_median_income_mxn * 12.0 / nullif((select lcu_per_usd from fx), 0)) as mx_median_income_usd
    from roles r
    left join us on r.role_id = us.role_id
    left join mx on r.role_id = mx.role_id
)
select
    role_id,
    role_name,
    role_family,
    is_derived,
    us_employment,
    mx_employment,
    case when us_employment > 0
        then round(mx_employment * 1.0 / us_employment, 4) end as mx_to_us_employment_ratio,
    us_median_wage_usd,
    mx_median_income_mxn,
    mx_median_income_usd,
    case when us_median_wage_usd > 0 and mx_median_income_usd is not null
        then round(us_median_wage_usd * 1.0 / mx_median_income_usd, 2) end as us_to_mx_wage_ratio,
    overall_exposure_index,
    automation_index,
    augmentation_index
from combined
where us_employment is not null or mx_employment is not null
