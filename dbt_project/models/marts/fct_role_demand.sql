{{ config(materialized='table') }}

select
    cast(d.posted_month as date) as date_key,
    d.country_code as country_key,
    d.role_id as role_key,
    d.posted_month,
    d.postings,
    d.companies,
    d.remote_share,
    d.salary_observations,
    d.median_salary_min,
    d.median_salary_max,
    d.source_count,
    d.sources
from {{ ref('int_role_demand') }} d
