{{ config(materialized='table') }}

with roles as (
    select * from {{ ref('dim_role') }} where is_tech
),
demand as (
    select
        role_id,
        sum(postings) as postings_last_12_months,
        sum(case when country_code = 'US' then postings else 0 end) as us_postings_last_12_months,
        sum(case when country_code = 'MX' then postings else 0 end) as mx_postings_last_12_months,
        max(posted_month) as latest_posting_month
    from {{ ref('int_role_demand') }}
    where posted_month >= (select max(posted_month) - interval 11 month from {{ ref('int_role_demand') }})
    group by 1
),
salary as (
    select
        s.role_key as role_id,
        count(*) as salary_observations,
        round(median(s.annual_salary_midpoint_usd)) as median_salary_usd
    from {{ ref('fct_salary_observations') }} s
    where s.is_plausible
      and s.posted_month >= (select max(posted_month) - interval 11 month from {{ ref('fct_salary_observations') }})
    group by 1
)
select
    r.role_id,
    r.role_name,
    r.role_family,
    r.is_derived,
    r.official_measurement,
    r.official_employment_2025,
    r.official_median_wage_usd,
    r.projected_employment_2035,
    r.projected_change_pct,
    r.projected_annual_openings,
    r.overall_exposure_index,
    r.automation_index,
    r.augmentation_index,
    r.human_judgment_index,
    r.exposure_coverage,
    case
        when r.overall_exposure_index >= 0.80 then 'Very high'
        when r.overall_exposure_index >= 0.65 then 'High'
        when r.overall_exposure_index >= 0.45 then 'Moderate'
        else 'Low'
    end as exposure_band,
    round(r.automation_index - r.augmentation_index, 4) as net_automation_pressure,
    round(r.augmentation_index - r.automation_index, 4) as augmentation_advantage,
    cast(d.postings_last_12_months as bigint) as postings_last_12_months,
    cast(d.us_postings_last_12_months as bigint) as us_postings_last_12_months,
    cast(d.mx_postings_last_12_months as bigint) as mx_postings_last_12_months,
    d.latest_posting_month,
    s.salary_observations,
    s.median_salary_usd,
    round(percent_rank() over (order by r.overall_exposure_index desc), 4) as exposure_rank_pct,
    round(percent_rank() over (order by r.automation_index desc), 4) as automation_rank_pct,
    round(percent_rank() over (order by r.augmentation_index desc), 4) as augmentation_rank_pct,
    case
        when r.automation_index >= 0.65 and r.augmentation_index < 0.55 then 'Displacement pressure'
        when r.automation_index >= 0.55 and r.augmentation_index >= 0.55 then 'High transformation'
        when r.automation_index < 0.55 and r.augmentation_index >= 0.55 then 'Augmentation-led'
        else 'Lower measured pressure'
    end as pressure_tier
from roles r
left join demand d on r.role_id = d.role_id
left join salary s on r.role_id = s.role_id
