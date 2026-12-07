{{ config(materialized='table') }}

-- How the role composition of each skill changes over time.
-- role_share = postings of a role mentioning the skill / all postings
-- mentioning that skill in the year. share_change_3y compares with three years
-- earlier for the same skill-role pair.

with hn_postings as (
    select posting_id, posted_month, role_id
    from {{ ref('stg_postings') }}
    where source = '{{ var("skills_trend_source") }}'
      and is_tech
      and posted_month is not null
      and role_id is not null
),
posting_skills as (
    select
        cast(year(h.posted_month) as integer) as year,
        ps.skill_id,
        h.role_id,
        count(distinct h.posting_id) as postings
    from hn_postings h
    inner join {{ ref('stg_posting_skills') }} ps
        on h.posting_id = ps.posting_id and ps.source = '{{ var("skills_trend_source") }}'
    group by 1, 2, 3
),
skill_totals as (
    select year, skill_id, sum(postings) as skill_postings
    from posting_skills
    group by 1, 2
),
shares as (
    select
        ps.year,
        ps.skill_id,
        ps.role_id,
        ps.postings,
        st.skill_postings,
        round(ps.postings * 1.0 / nullif(st.skill_postings, 0), 4) as role_share
    from posting_skills ps
    inner join skill_totals st using (year, skill_id)
),
with_history as (
    select
        *,
        lag(role_share, 3) over (partition by skill_id, role_id order by year) as role_share_3y_ago
    from shares
)
select
    w.year,
    w.skill_id,
    s.skill_name,
    s.is_ai_related,
    w.role_id,
    r.role_name,
    w.postings,
    w.skill_postings,
    w.role_share,
    w.role_share_3y_ago,
    round(w.role_share - w.role_share_3y_ago, 4) as share_change_3y,
    rank() over (partition by w.year, w.skill_id order by w.postings desc) as role_rank
from with_history w
left join {{ ref('dim_skill') }} s on w.skill_id = s.skill_id
left join {{ ref('dim_role') }} r on w.role_id = r.role_id
