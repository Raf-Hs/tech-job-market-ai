{{ config(materialized='table') }}

with bounds as (
    select max(posted_month) as latest_posting_month from {{ ref('int_role_demand') }}
),
demand as (
    select
        d.role_id,
        sum(case when d.posted_month >= b.latest_posting_month - interval 11 month then d.postings else 0 end) as postings_last_12m,
        sum(case when d.posted_month between b.latest_posting_month - interval 23 month
                 and b.latest_posting_month - interval 12 month then d.postings else 0 end) as postings_prior_12m
    from {{ ref('int_role_demand') }} d
    cross join bounds b
    group by 1
),
roles as (
    select * from {{ ref('dim_role') }} where is_tech
),
scored as (
    select
        r.role_id,
        r.role_name,
        r.role_family,
        r.is_derived,
        r.official_measurement,
        r.official_employment_2025,
        r.official_median_wage_usd,
        r.projected_change_pct,
        r.overall_exposure_index,
        r.automation_index,
        r.augmentation_index,
        r.human_judgment_index,
        d.postings_last_12m,
        d.postings_prior_12m,
        case when d.postings_prior_12m > 0
            then round(d.postings_last_12m * 1.0 / d.postings_prior_12m - 1, 4) end as observed_posting_change,
        round(
            0.45 * coalesce(r.automation_index, 0)
            + 0.30 * coalesce(r.overall_exposure_index, 0)
            + 0.25 * (1 - coalesce(r.augmentation_index, 0))
        , 4) as displacement_risk_score
    from roles r
    left join demand d on r.role_id = d.role_id
)
select
    *,
    ntile(4) over (order by displacement_risk_score desc) as risk_quartile,
    case ntile(4) over (order by displacement_risk_score desc)
        when 1 then 'Very high'
        when 2 then 'High'
        when 3 then 'Moderate'
        else 'Low'
    end as risk_tier,
    case
        when r.augmentation_index >= r.automation_index then 'Augmentation buffer'
        when r.automation_index - r.augmentation_index >= 0.15 then 'Automation-dominant'
        else 'Balanced'
    end as exposure_balance
from scored r
