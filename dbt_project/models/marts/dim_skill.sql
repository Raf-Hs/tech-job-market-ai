{{ config(materialized='table') }}

with skills as (
    select * from {{ ref('skills') }}
),
skill_demand as (
    select
        skill_id,
        sum(postings_with_skill) as postings_all_time,
        sum(case when posted_month >= (
            select max(posted_month) - interval 11 month from {{ ref('int_skill_demand') }}
        ) then postings_with_skill else 0 end) as postings_last_12_months,
        max(posted_month) as latest_posting_month
    from {{ ref('int_skill_demand') }}
    group by 1
)
select
    s.skill_id as skill_key,
    s.skill_id,
    s.skill_name,
    s.category,
    s.analysis_group,
    s.is_ai_related,
    s.is_legacy,
    s.aliases_regex,
    coalesce(d.postings_all_time, 0) as postings_all_time,
    coalesce(d.postings_last_12_months, 0) as postings_last_12_months,
    d.latest_posting_month
from skills s
left join skill_demand d on s.skill_id = d.skill_id
