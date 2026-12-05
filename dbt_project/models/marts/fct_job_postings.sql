{{ config(materialized='table') }}

-- Posting-level fact: one row per distinct posting across all collected
-- sources. This is the atomic grain behind fct_role_demand and fct_skill_demand.
-- Salary fields are the raw annualised values; fct_salary_observations adds the
-- USD conversion and the plausibility flag.

select
    p.posting_id as posting_key,
    p.posting_id,
    cast(p.posted_date as date) as date_key,
    p.country_code as country_key,
    p.role_id as role_key,
    case when p.source = 'hackernews' then 'hackernews_whoishiring'
         else p.source end as source_key,
    p.source,
    p.posted_month,
    p.is_tech,
    p.is_remote,
    p.title,
    p.company,
    p.description_chars,
    p.salary_raw,
    p.salary_currency,
    p.salary_period,
    p.salary_period_assumed,
    p.salary_confidence,
    p.annual_salary_min,
    p.annual_salary_max
from {{ ref('stg_postings') }} p
where p.posting_id is not null
