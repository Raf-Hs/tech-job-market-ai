{{ config(materialized='table') }}

with oews as (
    select * from {{ ref('stg_oews_wide') }}
),
projections as (
    select
        replace(occupation_code, '-', '') as soc_code,
        max(employment_2025) as employment_2025,
        max(employment_2035) as employment_2035,
        max(employment_change) as employment_change,
        max(employment_percent_change) as employment_percent_change,
        max(annual_openings) as annual_openings,
        max(median_annual_wage_2025) as median_annual_wage_2025
    from {{ ref('stg_projections') }}
    group by 1
),
features as (
    select * from {{ ref('int_onet_soc_features') }}
),
exposure as (
    select * from {{ ref('int_occupation_exposure') }}
),
ability as (
    select * from {{ ref('int_onet_ability_profile') }}
),
role_map as (
    select soc_code, role_id, measurement_note
    from {{ ref('occupation_soc') }}
)
select
    o.soc_code as occupation_key,
    o.soc_code,
    o.soc_code_dashed,
    o.occupation_title,
    o.occupation_level,
    o.is_tech_soc,
    rm.role_id,
    o.employment as oews_employment_2025,
    o.employment_rse,
    o.annual_mean_wage as oews_annual_mean_wage,
    o.annual_median_wage as oews_annual_median_wage,
    o.annual_p10_wage,
    o.annual_p90_wage,
    o.location_quotient,
    p.employment_2025 as projected_employment_2025,
    p.employment_2035 as projected_employment_2035,
    p.employment_change as projected_employment_change,
    p.employment_percent_change as projected_change_pct,
    p.annual_openings as projected_annual_openings,
    p.median_annual_wage_2025 as projected_median_annual_wage,
    f.cognitive_profile,
    f.routine_intensity,
    f.human_judgment_profile,
    f.social_interaction,
    f.physical_intensity,
    f.job_zone,
    f.task_count,
    f.emerging_task_count,
    f.ai_or_sme_task_count,
    f.technology_skill_count,
    f.hot_technology_count,
    e.overall_exposure_index,
    e.automation_index,
    e.augmentation_index,
    e.exposure_band,
    e.aioe_percentile,
    e.eloundou_gamma,
    ab.analytical_ability,
    ab.communication_ability,
    ab.technical_knowledge,
    ab.investigative_interest,
    ab.social_interest,
    ab.conventional_interest
from oews o
left join projections p on o.soc_code = p.soc_code
left join features f on o.soc_code = f.soc_code
left join exposure e on o.soc_code = e.soc_code
left join ability ab on o.soc_code = ab.soc_code
left join role_map rm on o.soc_code_dashed = rm.soc_code
