{{ config(materialized='table') }}

with postings as (
    select
        country_code,
        role_id,
        posted_month,
        source,
        posting_id,
        company,
        is_remote,
        annual_salary_min,
        annual_salary_max
    from {{ ref('stg_postings') }}
    where is_tech and role_id is not null and posted_month is not null
),
aggregated as (
    select
        country_code,
        role_id,
        posted_month,
        count(distinct posting_id) as postings,
        count(distinct company) as companies,
        round(avg(case when is_remote then 1.0 else 0.0 end), 4) as remote_share,
        count(annual_salary_min) as salary_observations,
        round(median(annual_salary_min), 0) as median_salary_min,
        round(median(annual_salary_max), 0) as median_salary_max,
        count(distinct source) as source_count,
        string_agg(distinct source, ', ' order by source) as sources
    from postings
    group by 1, 2, 3
)
select * from aggregated
