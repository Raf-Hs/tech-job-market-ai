{{ config(materialized='table') }}

-- Skill-pair co-occurrence by year on a single posting source.
-- Unordered pairs (skill_a < skill_b), minimum 20 co-occurring postings.
-- lift = pair share / (share a * share b); > 1 means more co-occurrence than
-- independence. Year-over-year lift change is only defined for pairs present
-- in both years.

with hn_postings as (
    select posting_id, posted_month
    from {{ ref('stg_postings') }}
    where source = '{{ var("skills_trend_source") }}'
      and is_tech
      and posted_month is not null
),
posting_skills as (
    select h.posting_id, cast(year(h.posted_month) as integer) as year, ps.skill_id
    from hn_postings h
    inner join {{ ref('stg_posting_skills') }} ps
        on h.posting_id = ps.posting_id and ps.source = '{{ var("skills_trend_source") }}'
),
totals as (
    select year, count(distinct posting_id) as tech_postings
    from posting_skills
    group by 1
),
skill_year as (
    select year, skill_id, count(distinct posting_id) as n_postings
    from posting_skills
    group by 1, 2
),
pairs as (
    select
        a.year,
        a.skill_id as skill_a,
        b.skill_id as skill_b,
        count(distinct a.posting_id) as n_pairs
    from posting_skills a
    inner join posting_skills b
        on a.posting_id = b.posting_id and a.year = b.year and a.skill_id < b.skill_id
    group by 1, 2, 3
),
enriched as (
    select
        p.year,
        p.skill_a,
        sa.skill_name as skill_a_name,
        sa.is_ai_related as skill_a_is_ai,
        p.skill_b,
        sb.skill_name as skill_b_name,
        sb.is_ai_related as skill_b_is_ai,
        p.n_pairs,
        ta.n_postings as n_postings_a,
        tb.n_postings as n_postings_b,
        t.tech_postings,
        round(p.n_pairs * 1.0 / nullif(t.tech_postings, 0), 4) as support,
        round(
            (p.n_pairs * 1.0 / nullif(t.tech_postings, 0))
            / nullif((ta.n_postings * 1.0 / t.tech_postings) * (tb.n_postings * 1.0 / t.tech_postings), 0)
        , 3) as lift,
        coalesce(sa.is_ai_related, false) or coalesce(sb.is_ai_related, false) as is_ai_pair,
        coalesce(sa.is_ai_related, false) and coalesce(sb.is_ai_related, false) as is_both_ai
    from pairs p
    inner join skill_year ta on p.year = ta.year and p.skill_a = ta.skill_id
    inner join skill_year tb on p.year = tb.year and p.skill_b = tb.skill_id
    inner join totals t on p.year = t.year
    left join {{ ref('dim_skill') }} sa on p.skill_a = sa.skill_id
    left join {{ ref('dim_skill') }} sb on p.skill_b = sb.skill_id
    where p.n_pairs >= 20
)
select
    *,
    lag(lift) over (partition by skill_a, skill_b order by year) as prior_year_lift,
    case when lag(lift) over (partition by skill_a, skill_b order by year) > 0
        then round(lift / lag(lift) over (partition by skill_a, skill_b order by year) - 1, 4)
    end as lift_yoy_change,
    rank() over (partition by year order by lift desc) as lift_rank_in_year,
    rank() over (partition by year order by n_pairs desc) as volume_rank_in_year
from enriched
