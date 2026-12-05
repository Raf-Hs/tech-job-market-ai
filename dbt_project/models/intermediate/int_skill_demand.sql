{{ config(materialized='table') }}

with posting_skills as (
    select
        p.country_code,
        p.role_id,
        p.posted_month,
        ps.skill_id,
        count(distinct p.posting_id) as postings_with_skill
    from {{ ref('stg_postings') }} p
    inner join {{ ref('stg_posting_skills') }} ps
        on p.posting_id = ps.posting_id and p.source = ps.source
    where p.is_tech and p.role_id is not null and p.posted_month is not null
    group by 1, 2, 3, 4
),
totals as (
    select
        country_code,
        role_id,
        posted_month,
        count(distinct posting_id) as total_postings
    from {{ ref('stg_postings') }}
    where is_tech and role_id is not null and posted_month is not null
    group by 1, 2, 3
)
select
    ps.country_code,
    ps.role_id,
    ps.posted_month,
    ps.skill_id,
    s.skill_name,
    s.category,
    s.analysis_group,
    s.is_ai_related,
    s.is_legacy,
    ps.postings_with_skill,
    t.total_postings,
    round(ps.postings_with_skill * 1.0 / nullif(t.total_postings, 0), 4) as posting_penetration
from posting_skills ps
left join totals t
    on ps.country_code = t.country_code
    and ps.role_id = t.role_id
    and ps.posted_month = t.posted_month
left join {{ ref('skills') }} s on ps.skill_id = s.skill_id
