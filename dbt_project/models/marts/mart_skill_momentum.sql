{{ config(materialized='table') }}

-- Annual skill momentum, computed on a single posting source
-- (skills_trend_source, default Hacker News) so that a change in source mix
-- cannot masquerade as skill growth.
--
-- penetration = postings mentioning the skill / tech postings that year.
-- A posting can mention many skills, so penetrations do not sum to 1.
-- trend_label uses a +/-20% year-over-year band and is descriptive, not a test
-- of statistical significance.

with hn_postings as (
    select posting_id, posted_month
    from {{ ref('stg_postings') }}
    where source = '{{ var("skills_trend_source") }}'
      and is_tech
      and posted_month is not null
),
totals as (
    select cast(year(posted_month) as integer) as year,
           count(distinct posting_id) as tech_postings
    from hn_postings
    group by 1
),
skill_year as (
    select
        cast(year(h.posted_month) as integer) as year,
        ps.skill_id,
        count(distinct h.posting_id) as postings_with_skill
    from hn_postings h
    inner join {{ ref('stg_posting_skills') }} ps
        on h.posting_id = ps.posting_id and ps.source = '{{ var("skills_trend_source") }}'
    group by 1, 2
),
joined as (
    select
        sy.year,
        sy.skill_id,
        s.skill_name,
        s.category,
        s.is_ai_related,
        s.is_legacy,
        sy.postings_with_skill,
        t.tech_postings,
        round(sy.postings_with_skill * 1.0 / nullif(t.tech_postings, 0), 4) as penetration
    from skill_year sy
    inner join totals t using (year)
    left join {{ ref('dim_skill') }} s on sy.skill_id = s.skill_id
),
with_lags as (
    select
        *,
        lag(penetration, 1) over (partition by skill_id order by year) as prior_penetration,
        lag(penetration, 3) over (partition by skill_id order by year) as penetration_3y_ago,
        lag(postings_with_skill, 3) over (partition by skill_id order by year) as postings_3y_ago,
        lag(postings_with_skill, 1) over (partition by skill_id order by year) as prior_postings
    from joined
)
select
    year,
    skill_id,
    skill_name,
    category,
    is_ai_related,
    is_legacy,
    postings_with_skill,
    tech_postings,
    penetration,
    prior_postings,
    prior_penetration,
    penetration_3y_ago,
    postings_3y_ago,
    case when prior_penetration > 0
        then round(penetration / prior_penetration - 1, 4) end as yoy_change,
    case when penetration_3y_ago > 0 and coalesce(postings_3y_ago, 0) >= 10
        then round(penetration / penetration_3y_ago - 1, 4) end as change_3y,
    postings_with_skill >= 30 as is_reliable,
    case
        when prior_penetration is null then 'New'
        when penetration / prior_penetration - 1 >= 0.20 then 'Rising'
        when penetration / prior_penetration - 1 <= -0.20 then 'Declining'
        else 'Stable'
    end as trend_label,
    case when prior_penetration > 0
        then rank() over (partition by year order by penetration / prior_penetration - 1 desc)
    end as yoy_rank
from with_lags
