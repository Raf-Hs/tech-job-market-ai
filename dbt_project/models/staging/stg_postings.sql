{{ config(materialized='view') }}

with unioned as (
    select * from {{ source('bronze', 'remotive_postings') }}
    union all by name
    select * from {{ source('bronze', 'arbeitnow_postings') }}
    union all by name
    select * from {{ source('bronze', 'remoteok_postings') }}
    union all by name
    select * from {{ source('bronze', 'jobicy_postings') }}
    union all by name
    select * from {{ source('bronze', 'himalayas_postings') }}
    union all by name
    select * from {{ source('bronze', 'hackernews_postings') }}
)
select
    posting_id,
    source,
    title,
    title_normalized,
    company,
    location_raw,
    coalesce(country_code, 'XX') as country_code,
    role_id,
    is_tech,
    is_remote,
    coalesce(try_cast(posted_date as date), cast(posted_at as date)) as posted_date,
    date_trunc('month', coalesce(try_cast(posted_date as date), cast(posted_at as date))) as posted_month,
    url,
    category,
    job_type,
    tags,
    salary_raw,
    salary_currency,
    salary_period,
    salary_period_assumed,
    cast(salary_min as double) as salary_min,
    cast(salary_max as double) as salary_max,
    cast(annual_salary_min as double) as annual_salary_min,
    cast(annual_salary_max as double) as annual_salary_max,
    salary_confidence,
    description_chars,
    thread_period,
    _ingested_at,
    _batch_id
from unioned
where posting_id is not null
