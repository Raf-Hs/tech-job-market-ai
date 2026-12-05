{{ config(materialized='table') }}

-- AI skill adoption, counted on distinct postings.
--
-- A posting that mentions five AI skills is still one AI posting. Counting
-- skill mentions instead of postings would inflate the share, so both the
-- numerator and denominator are DISTINCT posting counts.

with tech as (
    select
        country_code,
        cast(year(posted_month) as integer) as year,
        count(distinct posting_id) as tech_postings
    from {{ ref('stg_postings') }}
    where is_tech and posted_month is not null
    group by 1, 2
),
ai as (
    select
        p.country_code,
        cast(year(p.posted_month) as integer) as year,
        count(distinct p.posting_id) as ai_skill_postings
    from {{ ref('stg_postings') }} p
    inner join {{ ref('stg_posting_skills') }} ps
        on p.posting_id = ps.posting_id and p.source = ps.source
    inner join {{ ref('skills') }} s on ps.skill_id = s.skill_id
    where p.is_tech and p.posted_month is not null and s.is_ai_related
    group by 1, 2
),
max_year as (
    select cast(year(max(posted_month)) as integer) as latest_year
    from {{ ref('stg_postings') }}
)
select
    t.country_code as country_key,
    t.year,
    coalesce(a.ai_skill_postings, 0) as ai_skill_postings,
    t.tech_postings,
    round(coalesce(a.ai_skill_postings, 0) * 1.0 / nullif(t.tech_postings, 0), 4) as ai_skill_posting_share,
    t.year >= (select latest_year from max_year) as is_partial_year
from tech t
left join ai a on t.country_code = a.country_code and t.year = a.year
