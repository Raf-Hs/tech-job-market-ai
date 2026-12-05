{{ config(materialized='table') }}

-- Salary distribution by skill from postings with an explicit, plausible salary.
--
-- Caveats (also surfaced in the dashboard):
--   * Only ~10% of postings disclose pay, and disclosure is not random.
--   * A posting mentions many skills, so skill samples overlap heavily.
--   * Medians are not adjusted for role, seniority or country; they are
--     descriptive associations, not returns to learning a skill.
-- Skills with fewer than 20 salary observations are omitted, and is_reliable
-- marks at least 50 observations.

with salary_postings as (
    select
        salary_observation_key as posting_id,
        annual_salary_midpoint_usd
    from {{ ref('fct_salary_observations') }}
    where is_plausible
),
posting_skills as (
    select distinct posting_id, skill_id
    from {{ ref('stg_posting_skills') }}
),
joined as (
    select
        ps.skill_id,
        sp.annual_salary_midpoint_usd
    from posting_skills ps
    inner join salary_postings sp using (posting_id)
),
overall as (
    select median(annual_salary_midpoint_usd) as overall_median
    from salary_postings
),
aggregated as (
    select
        skill_id,
        count(*) as n_observations,
        median(annual_salary_midpoint_usd) as median_salary_usd,
        quantile_cont(annual_salary_midpoint_usd, 0.25) as p25_salary_usd,
        quantile_cont(annual_salary_midpoint_usd, 0.75) as p75_salary_usd
    from joined
    group by 1
    having count(*) >= 20
)
select
    a.skill_id,
    s.skill_name,
    s.category,
    s.analysis_group,
    s.is_ai_related,
    a.n_observations,
    round(a.median_salary_usd) as median_salary_usd,
    round(a.p25_salary_usd) as p25_salary_usd,
    round(a.p75_salary_usd) as p75_salary_usd,
    round(o.overall_median) as overall_median_salary_usd,
    round(a.median_salary_usd / nullif(o.overall_median, 0) - 1, 4) as premium_vs_all,
    a.n_observations >= 50 as is_reliable
from aggregated a
left join {{ ref('dim_skill') }} s on a.skill_id = s.skill_id
cross join overall o
