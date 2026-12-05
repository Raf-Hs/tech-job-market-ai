{{ config(materialized='table') }}

-- Role-level exposure: employment-weighted average of SOC exposure within each
-- role. Weights renormalise over SOCs that actually have each measure, so a
-- missing source row does not silently depress the index. Coverage is reported.

with bridge as (
    select
        role_id,
        role_name,
        role_family,
        is_derived,
        is_tech,
        soc_code,
        soc_code_compact,
        exposure_weight,
        is_primary_owner
    from {{ ref('int_role_soc_bridge') }}
),
exposure as (
    select * from {{ ref('int_occupation_exposure') }}
),
joined as (
    select
        b.*,
        e.overall_exposure_index,
        e.automation_index,
        e.augmentation_index,
        e.human_judgment_index,
        e.cognitive_profile,
        e.routine_intensity,
        e.social_interaction,
        e.physical_intensity,
        e.job_zone,
        e.emerging_task_count,
        e.ai_or_sme_task_count,
        e.hot_technology_count,
        e.exposure_band,
        e.gamma_percentile,
        e.aioe_percentile
    from bridge b
    left join exposure e on b.soc_code_compact = e.soc_code
)
select
    role_id,
    role_name,
    role_family,
    is_derived,
    is_tech,
    count(*) as soc_count,
    sum(case when is_primary_owner then 1 else 0 end) as primary_soc_count,
    round(
        sum(exposure_weight * overall_exposure_index)
        / nullif(sum(case when overall_exposure_index is not null then exposure_weight end), 0)
    , 4) as overall_exposure_index,
    round(
        sum(exposure_weight * automation_index)
        / nullif(sum(case when automation_index is not null then exposure_weight end), 0)
    , 4) as automation_index,
    round(
        sum(exposure_weight * augmentation_index)
        / nullif(sum(case when augmentation_index is not null then exposure_weight end), 0)
    , 4) as augmentation_index,
    round(
        sum(exposure_weight * human_judgment_index)
        / nullif(sum(case when human_judgment_index is not null then exposure_weight end), 0)
    , 4) as human_judgment_index,
    round(
        sum(exposure_weight * cognitive_profile)
        / nullif(sum(case when cognitive_profile is not null then exposure_weight end), 0)
    , 4) as cognitive_profile,
    round(
        sum(exposure_weight * routine_intensity)
        / nullif(sum(case when routine_intensity is not null then exposure_weight end), 0)
    , 4) as routine_intensity,
    round(
        sum(exposure_weight * social_interaction)
        / nullif(sum(case when social_interaction is not null then exposure_weight end), 0)
    , 4) as social_interaction,
    round(
        sum(exposure_weight * physical_intensity)
        / nullif(sum(case when physical_intensity is not null then exposure_weight end), 0)
    , 4) as physical_intensity,
    round(sum(exposure_weight * coalesce(emerging_task_count, 0)), 1) as emerging_task_count,
    round(sum(exposure_weight * coalesce(ai_or_sme_task_count, 0)), 1) as ai_or_sme_task_count,
    round(sum(exposure_weight * coalesce(hot_technology_count, 0)), 1) as hot_technology_count,
    sum(case when overall_exposure_index is not null then exposure_weight else 0 end) as exposure_coverage,
    sum(case when automation_index is not null then exposure_weight else 0 end) as automation_coverage,
    sum(case when augmentation_index is not null then exposure_weight else 0 end) as augmentation_coverage
from joined
group by 1, 2, 3, 4, 5
