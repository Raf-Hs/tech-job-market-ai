{{ config(materialized='table') }}

-- Country skill specialisation in the latest 12 months of postings.
-- Specialisation (location quotient) = country skill share / global skill share.
-- A value above 1 means the skill is over-represented in that country's postings.

with recent as (
    select country_key, skill_key, postings_with_skill
    from {{ ref('fct_skill_demand') }}
    where posted_month >= (select max(posted_month) - interval 11 month from {{ ref('fct_skill_demand') }})
),
country_skill as (
    select country_key, skill_key, sum(postings_with_skill) as postings_with_skill
    from recent
    group by 1, 2
),
country_totals as (
    select country_key, sum(postings_with_skill) as country_skill_postings
    from country_skill
    group by 1
),
global_skill as (
    select skill_key, sum(postings_with_skill) as global_skill_postings
    from country_skill
    group by 1
),
global_total as (
    select sum(postings_with_skill) as global_skill_postings from country_skill
),
shares as (
    select
        cs.country_key,
        cs.skill_key,
        cs.postings_with_skill,
        ct.country_skill_postings,
        gs.global_skill_postings,
        gt.global_skill_postings as global_total,
        cs.postings_with_skill * 1.0 / nullif(ct.country_skill_postings, 0) as country_share,
        gs.global_skill_postings * 1.0 / nullif(gt.global_skill_postings, 0) as global_share
    from country_skill cs
    left join country_totals ct using (country_key)
    left join global_skill gs using (skill_key)
    cross join global_total gt
)
select
    country_key,
    skill_key,
    postings_with_skill,
    round(country_share, 4) as country_share,
    round(global_share, 4) as global_share,
    round(country_share / nullif(global_share, 0), 3) as specialization_lq,
    row_number() over (partition by country_key order by postings_with_skill desc) as country_skill_rank
from shares
where country_key <> 'XX' and postings_with_skill >= 10
