{{ config(materialized='table') }}

with postings as (
    select
        country_code,
        posted_month,
        posting_id,
        is_tech,
        is_remote,
        annual_salary_min
    from {{ ref('stg_postings') }}
    where posted_month is not null
)
select
    country_code,
    posted_month,
    count(distinct posting_id) as total_postings,
    count(distinct case when is_tech then posting_id end) as tech_postings,
    count(distinct case when is_remote then posting_id end) as remote_postings,
    count(case when is_tech and annual_salary_min is not null then 1 end) as tech_salary_observations
from postings
group by 1, 2
