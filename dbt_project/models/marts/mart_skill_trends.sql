{{ config(materialized='table') }}

with monthly as (
    select
        country_key,
        skill_key,
        posted_month,
        sum(postings_with_skill) as postings_with_skill,
        sum(total_postings) as total_postings
    from {{ ref('fct_skill_demand') }}
    group by 1, 2, 3
),
enriched as (
    select
        m.*,
        s.skill_name,
        s.category,
        s.analysis_group,
        s.is_ai_related,
        s.is_legacy,
        round(m.postings_with_skill * 1.0 / nullif(m.total_postings, 0), 4) as posting_penetration,
        lag(m.postings_with_skill, 12) over (partition by m.country_key, m.skill_key order by m.posted_month) as postings_12m_ago,
        avg(m.postings_with_skill) over (
            partition by m.country_key, m.skill_key order by m.posted_month
            rows between 2 preceding and current row
        ) as postings_3m_avg
    from monthly m
    left join {{ ref('dim_skill') }} s on m.skill_key = s.skill_id
)
select
    country_key,
    skill_key,
    posted_month,
    skill_name,
    category,
    analysis_group,
    is_ai_related,
    is_legacy,
    postings_with_skill,
    total_postings,
    posting_penetration,
    round(postings_3m_avg, 1) as postings_3m_avg,
    postings_12m_ago,
    case when postings_12m_ago > 0
        then round(postings_with_skill * 1.0 / postings_12m_ago - 1, 4) end as yoy_growth,
    row_number() over (partition by country_key, posted_month order by postings_with_skill desc) as monthly_skill_rank
from enriched
