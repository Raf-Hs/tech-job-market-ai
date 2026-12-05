{{ config(materialized='table') }}

-- Collapse O*NET survey ratings into one interpretable feature row per 6-digit SOC.
-- All indices are on a 0-1 scale. Raw O*NET importance/context ratings are 1-5,
-- so they are divided by 5. Missing elements are ignored by AVG().

with ratings as (
    select
        soc_code,
        element_id,
        scale_id,
        avg(data_value) as data_value
    from {{ ref('stg_onet_ratings') }}
    where data_value is not null
    group by 1, 2, 3
),
features as (
    select
        soc_code,
        -- Cognitive / analytical intensity
        avg(case when scale_id = 'IM' and element_id in (
            '4.A.2.a.4',  -- Analyzing Data or Information
            '4.A.2.a.2',  -- Processing Information
            '4.A.2.b.1',  -- Making Decisions and Solving Problems
            '4.A.2.b.4',  -- Developing Objectives and Strategies
            '4.A.2.b.6',  -- Organizing, Planning, and Prioritizing Work
            '2.A.2.a',    -- Critical Thinking
            '2.B.2.i',    -- Complex Problem Solving
            '2.A.1.e',    -- Mathematics
            '2.B.4.g'     -- Systems Analysis
        ) then data_value / 5.0 end) as cognitive_profile,
        -- Routine / machine-like task structure
        avg(case when scale_id = 'CX' and element_id in (
            '4.C.3.b.7',  -- Importance of Repeating Same Tasks
            '4.C.3.d.3',  -- Pace Determined by Speed of Equipment
            '4.C.3.b.2'   -- Degree of Automation
        ) then data_value / 5.0 end) as routine_intensity,
        -- Human judgment, care and persuasion
        avg(case when scale_id = 'IM' and element_id in (
            '2.B.4.e',    -- Judgment and Decision Making
            '2.B.1.a',    -- Social Perceptiveness
            '2.B.1.d',    -- Negotiation
            '2.B.1.c',    -- Persuasion
            '4.A.4.a.5',  -- Assisting and Caring for Others
            '4.A.4.a.1'   -- Interpreting the Meaning of Information for Others
        ) then data_value / 5.0 end) as human_judgment_profile,
        -- Interpersonal contact
        avg(case when scale_id = 'CX' and element_id in (
            '4.C.1.a.4',    -- Contact With Others
            '4.C.1.a.2.l',  -- Face-to-Face Discussions
            '4.C.1.b.1.g'   -- Coordinate or Lead Others
        ) then data_value / 5.0 end) as social_interaction,
        -- Physical / manual content
        avg(case when scale_id = 'IM' and element_id in (
            '4.A.3.a.1',  -- Performing General Physical Activities
            '4.A.3.a.2',  -- Handling and Moving Objects
            '4.A.3.a.4'   -- Operating Vehicles or Equipment
        ) then data_value / 5.0 end) as physical_intensity
    from ratings
    group by 1
),
task_counts as (
    select
        soc_code,
        count(*) as task_count,
        sum(case when task_type = 'Core' then 1 else 0 end) as core_task_count,
        sum(case when is_emerging then 1 else 0 end) as emerging_task_count,
        sum(case when is_emerging and is_ai_or_sme_source then 1 else 0 end) as ai_or_sme_task_count
    from {{ ref('stg_onet_tasks') }}
    group by 1
),
tech_skills as (
    select
        soc_code,
        count(distinct commodity_title) as technology_skill_count,
        sum(case when hot_technology then 1 else 0 end) as hot_technology_count,
        sum(case when in_demand then 1 else 0 end) as in_demand_technology_count
    from {{ ref('stg_onet_technology_skills') }}
    group by 1
),
alt_titles as (
    select soc_code, count(distinct alternate_title) as alternate_title_count
    from {{ ref('stg_onet_alternate_titles') }}
    group by 1
),
job_zones as (
    select soc_code, max(job_zone) as job_zone
    from {{ ref('stg_onet_job_zones') }}
    group by 1
),
occupation_titles as (
    select
        soc_code,
        max(occupation_title) as onet_occupation_title,
        max(description) as onet_description
    from {{ ref('stg_onet_occupations') }}
    group by 1
)
select
    f.soc_code,
    o.onet_occupation_title,
    o.onet_description,
    round(f.cognitive_profile, 4) as cognitive_profile,
    round(f.routine_intensity, 4) as routine_intensity,
    round(f.human_judgment_profile, 4) as human_judgment_profile,
    round(f.social_interaction, 4) as social_interaction,
    round(f.physical_intensity, 4) as physical_intensity,
    coalesce(tc.task_count, 0) as task_count,
    coalesce(tc.core_task_count, 0) as core_task_count,
    coalesce(tc.emerging_task_count, 0) as emerging_task_count,
    coalesce(tc.ai_or_sme_task_count, 0) as ai_or_sme_task_count,
    coalesce(ts.technology_skill_count, 0) as technology_skill_count,
    coalesce(ts.hot_technology_count, 0) as hot_technology_count,
    coalesce(ts.in_demand_technology_count, 0) as in_demand_technology_count,
    coalesce(alt.alternate_title_count, 0) as alternate_title_count,
    jz.job_zone
from features f
left join occupation_titles o using (soc_code)
left join task_counts tc using (soc_code)
left join tech_skills ts using (soc_code)
left join alt_titles alt using (soc_code)
left join job_zones jz using (soc_code)
