{{ config(materialized='table') }}

-- Occupation-level AI exposure indices.
--
-- Sources:
--   * Eloundou et al. (2023) GPT exposure: beta = direct (E1), gamma = overall.
--     E2 (complementary) = gamma - beta, which is non-negative in the data.
--   * Felten et al. (2021) AIOE percentile.
--   * O*NET 29.3 cognitive and routine task features.
--
-- Overall exposure is a weighted blend of Eloundou gamma and Felten percentile.
-- Automation and augmentation are separate, explicitly weighted constructs; they
-- are not probabilities and they are not direct measures of job loss or creation.

with eloundou as (
    select
        soc_code,
        avg(dv_rating_gamma) as eloundou_gamma,
        avg(direct_exposure_e1) as direct_exposure_e1,
        avg(complementary_exposure_e2) as complementary_exposure_e2,
        avg(human_rating_gamma) as human_rating_gamma,
        count(*) as eloundou_detail_rows,
        max(occupation_title) as eloundou_title
    from {{ ref('stg_eloundou') }}
    group by 1
),
felten as (
    -- Felten AIOE is published on 2010 SOC codes. Map to 2018 SOC before
    -- joining. Many-to-one mappings (e.g. two software developer codes) are
    -- averaged; this is an approximation and is documented in the methodology.
    select
        coalesce(replace(cw.soc_2018, '-', ''), f.soc_code) as soc_code,
        avg(f.aioe) as aioe,
        avg(f.aioe_percentile) as aioe_percentile,
        avg(f.aioe_zscore) as aioe_zscore,
        max(f.occupation_title) as felten_title
    from {{ ref('stg_felten') }} f
    left join {{ ref('soc_2010_to_2018') }} cw on f.soc_code_dashed = cw.soc_2010
    group by 1
),
base as (
    select
        coalesce(e.soc_code, f.soc_code, o.soc_code) as soc_code,
        coalesce(f.felten_title, o.onet_occupation_title, e.eloundou_title) as occupation_title,
        e.eloundou_gamma,
        e.human_rating_gamma,
        e.direct_exposure_e1,
        e.complementary_exposure_e2,
        e.eloundou_detail_rows,
        f.aioe,
        f.aioe_percentile,
        f.aioe_zscore,
        o.cognitive_profile,
        o.routine_intensity,
        o.human_judgment_profile,
        o.social_interaction,
        o.physical_intensity,
        o.job_zone,
        o.emerging_task_count,
        o.ai_or_sme_task_count,
        o.hot_technology_count
    from eloundou e
    full outer join felten f on e.soc_code = f.soc_code
    full outer join {{ ref('int_onet_soc_features') }} o
        on coalesce(e.soc_code, f.soc_code) = o.soc_code
),
scored as (
    select
        *,
        case when direct_exposure_e1 is not null
            then percent_rank() over (order by direct_exposure_e1) end as e1_percentile,
        case when complementary_exposure_e2 is not null
            then percent_rank() over (order by complementary_exposure_e2) end as e2_percentile,
        case when eloundou_gamma is not null
            then percent_rank() over (order by eloundou_gamma) end as gamma_percentile
    from base
    where soc_code is not null
),
indexed as (
    select
        *,
        round(
            (
                {{ var('eloundou_weight') }} * coalesce(eloundou_gamma, 0)
                + {{ var('felten_weight') }} * coalesce(aioe_percentile, 0)
            ) / nullif(
                (case when eloundou_gamma is not null then {{ var('eloundou_weight') }} else 0 end)
                + (case when aioe_percentile is not null then {{ var('felten_weight') }} else 0 end)
            , 0)
        , 4) as overall_exposure_index,
        round(
            {{ var('automation_direct_weight') }} * e1_percentile
            + {{ var('automation_routine_weight') }} * routine_intensity
        , 4) as automation_index,
        round(
            {{ var('augmentation_complementary_weight') }} * e2_percentile
            + {{ var('augmentation_cognitive_weight') }} * cognitive_profile
        , 4) as augmentation_index
    from scored
)
select
    soc_code,
    occupation_title,
    eloundou_gamma,
    human_rating_gamma,
    direct_exposure_e1,
    complementary_exposure_e2,
    aioe,
    aioe_percentile,
    aioe_zscore,
    e1_percentile,
    e2_percentile,
    gamma_percentile,
    cognitive_profile,
    routine_intensity,
    human_judgment_profile,
    social_interaction,
    physical_intensity,
    job_zone,
    emerging_task_count,
    ai_or_sme_task_count,
    hot_technology_count,
    eloundou_detail_rows,
    case when aioe_percentile is not null then true else false end as aioe_available,
    overall_exposure_index,
    automation_index,
    augmentation_index,
    round(automation_index - augmentation_index, 4) as net_automation_pressure,
    round(augmentation_index - automation_index, 4) as augmentation_advantage,
    round(human_judgment_profile, 4) as human_judgment_index,
    case
        when overall_exposure_index >= {{ var('very_high_band') }} then 'Very high'
        when overall_exposure_index >= {{ var('high_band') }} then 'High'
        when overall_exposure_index >= {{ var('moderate_band') }} then 'Moderate'
        else 'Low'
    end as exposure_band,
    case
        when automation_index >= {{ var('very_high_band') }} then 'Very high'
        when automation_index >= {{ var('high_band') }} then 'High'
        when automation_index >= {{ var('moderate_band') }} then 'Moderate'
        else 'Low'
    end as automation_band,
    case
        when augmentation_index >= {{ var('very_high_band') }} then 'Very high'
        when augmentation_index >= {{ var('high_band') }} then 'High'
        when augmentation_index >= {{ var('moderate_band') }} then 'Moderate'
        else 'Low'
    end as augmentation_band
from indexed
