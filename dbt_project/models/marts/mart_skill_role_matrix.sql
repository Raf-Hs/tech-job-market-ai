{{ config(materialized='table') }}

-- Skill penetration by role: how often a skill appears within a role's postings.
-- penetration = postings of the role mentioning the skill / postings of the role.
-- Only role-skill combinations with at least 10 postings are kept, and roles
-- need at least 30 postings in total.

with postings as (
    select posting_id, role_id
    from {{ ref('stg_postings') }}
    where is_tech and role_id is not null
),
role_totals as (
    select role_id, count(distinct posting_id) as role_postings
    from postings
    group by 1
    having count(distinct posting_id) >= 30
),
posting_skills as (
    select distinct posting_id, skill_id
    from {{ ref('stg_posting_skills') }}
),
joined as (
    select p.role_id, ps.skill_id, count(distinct p.posting_id) as postings_with_skill
    from postings p
    inner join posting_skills ps using (posting_id)
    group by 1, 2
    having count(distinct p.posting_id) >= 10
)
select
    j.role_id,
    r.role_name,
    j.skill_id,
    s.skill_name,
    s.category,
    s.is_ai_related,
    j.postings_with_skill,
    rt.role_postings,
    round(j.postings_with_skill * 1.0 / nullif(rt.role_postings, 0), 4) as penetration,
    row_number() over (partition by j.role_id order by j.postings_with_skill desc) as skill_rank_in_role
from joined j
inner join role_totals rt using (role_id)
left join {{ ref('dim_role') }} r on j.role_id = r.role_id
left join {{ ref('dim_skill') }} s on j.skill_id = s.skill_id
