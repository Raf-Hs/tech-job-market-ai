{{ config(materialized='table') }}

-- Source quality scorecard for job postings.
--
-- Every column is a measured property of the collected postings, not a
-- judgement. quality_score is a transparent, weighted percentile composite
-- across sources (weights in dbt vars); it ranks the sources collected here and
-- is NOT an absolute measure of representativeness. None of these sources is a
-- probability sample of the labour market.

with postings as (
    select * from {{ ref('fct_job_postings') }}
),
canonical as (
    select
        posting_key,
        is_duplicate,
        is_cross_source_duplicate
    from {{ ref('int_posting_canonical') }}
),
skill_counts as (
    select posting_id, count(*) as n_skills
    from {{ ref('stg_posting_skills') }}
    group by 1
),
salary as (
    select
        salary_observation_key,
        is_plausible
    from {{ ref('fct_salary_observations') }}
),
aggregated as (
    select
        p.source_key,
        count(*) as postings,
        sum(case when p.is_tech then 1 else 0 end) as tech_postings,
        avg(case when p.is_tech then 1.0 else 0.0 end) as tech_share,
        avg(case when p.country_key <> 'XX' then 1.0 else 0.0 end) as country_identified_share,
        avg(case when p.is_remote then 1.0 else 0.0 end) as remote_share,
        sum(case when p.is_tech and p.annual_salary_min is not null then 1 else 0 end) * 1.0
            / nullif(sum(case when p.is_tech then 1 else 0 end), 0) as salary_disclosed_share,
        sum(case when p.salary_period_assumed then 1 else 0 end) * 1.0
            / nullif(sum(case when p.annual_salary_min is not null then 1 else 0 end), 0) as salary_period_assumed_share,
        sum(case when s.is_plausible then 1 else 0 end) * 1.0
            / nullif(count(s.salary_observation_key), 0) as salary_plausible_share,
        sum(coalesce(sc.n_skills, 0)) * 1.0 / count(*) as avg_skills_per_posting,
        median(p.description_chars) as median_description_chars,
        count(distinct case when p.is_tech then p.role_key end) as role_count,
        count(distinct case when p.country_key <> 'XX' then p.country_key end) as country_count,
        count(distinct p.posted_month) as months_observed,
        min(p.posted_month) as first_month,
        max(p.posted_month) as last_month,
        date_diff('day', max(p.posted_month),
                  (select max(posted_month) from postings)) as freshness_days,
        avg(case when c.is_duplicate then 1.0 else 0.0 end) as duplicate_share,
        avg(case when c.is_cross_source_duplicate then 1.0 else 0.0 end) as cross_source_duplicate_share
    from postings p
    left join canonical c on p.posting_key = c.posting_key
    left join skill_counts sc on p.posting_id = sc.posting_id
    left join salary s on p.posting_key = s.salary_observation_key
    group by 1
),
ranked as (
    select
        *,
        percent_rank() over (order by country_identified_share) as p_country_coverage,
        percent_rank() over (order by salary_disclosed_share) as p_salary_disclosure,
        percent_rank() over (order by avg_skills_per_posting) as p_skill_richness,
        percent_rank() over (order by role_count) as p_role_diversity,
        percent_rank() over (order by freshness_days desc) as p_freshness,
        percent_rank() over (order by duplicate_share desc) as p_uniqueness
    from aggregated
),
scored as (
    select
        *,
        round(
            {{ var('posting_quality_weights')['country_coverage'] }} * p_country_coverage
            + {{ var('posting_quality_weights')['salary_disclosure'] }} * p_salary_disclosure
            + {{ var('posting_quality_weights')['skill_richness'] }} * p_skill_richness
            + {{ var('posting_quality_weights')['role_diversity'] }} * p_role_diversity
            + {{ var('posting_quality_weights')['freshness'] }} * p_freshness
            + {{ var('posting_quality_weights')['uniqueness'] }} * p_uniqueness
        , 4) as quality_score
    from ranked
)
select
    sc.source_key,
    d.name as source_name,
    d.status as source_status,
    d.limitations as source_limitations,
    sc.postings,
    sc.tech_postings,
    round(sc.tech_share, 4) as tech_share,
    round(sc.country_identified_share, 4) as country_identified_share,
    round(sc.remote_share, 4) as remote_share,
    round(sc.salary_disclosed_share, 4) as salary_disclosed_share,
    round(sc.salary_period_assumed_share, 4) as salary_period_assumed_share,
    round(sc.salary_plausible_share, 4) as salary_plausible_share,
    round(sc.avg_skills_per_posting, 2) as avg_skills_per_posting,
    round(sc.median_description_chars) as median_description_chars,
    sc.role_count,
    sc.country_count,
    sc.months_observed,
    sc.first_month,
    sc.last_month,
    sc.freshness_days,
    round(sc.duplicate_share, 4) as duplicate_share,
    round(sc.cross_source_duplicate_share, 4) as cross_source_duplicate_share,
    round(sc.p_country_coverage, 3) as p_country_coverage,
    round(sc.p_salary_disclosure, 3) as p_salary_disclosure,
    round(sc.p_skill_richness, 3) as p_skill_richness,
    round(sc.p_role_diversity, 3) as p_role_diversity,
    round(sc.p_freshness, 3) as p_freshness,
    round(sc.p_uniqueness, 3) as p_uniqueness,
    sc.quality_score,
    rank() over (order by sc.quality_score desc) as quality_rank
from scored sc
left join {{ ref('dim_data_source') }} d on sc.source_key = d.id
