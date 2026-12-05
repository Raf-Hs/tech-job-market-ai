{{ config(materialized='table') }}

with role_month as (
    select
        d.country_key,
        d.role_key,
        d.posted_month,
        d.postings,
        d.companies,
        d.remote_share,
        d.salary_observations
    from {{ ref('fct_role_demand') }} d
),
country_month as (
    select
        country_code,
        posted_month,
        total_postings,
        tech_postings,
        remote_postings
    from {{ ref('int_country_demand') }}
),
joined as (
    select
        r.country_key,
        r.role_key,
        r.posted_month,
        r.postings,
        r.companies,
        r.remote_share,
        r.salary_observations,
        c.total_postings as country_total_postings,
        c.tech_postings as country_tech_postings,
        c.remote_postings as country_remote_postings,
        avg(r.postings) over (
            partition by r.country_key, r.role_key order by r.posted_month
            rows between 2 preceding and current row
        ) as postings_3m_avg,
        lag(r.postings, 12) over (partition by r.country_key, r.role_key order by r.posted_month) as postings_12m_ago
    from role_month r
    left join country_month c
        on r.country_key = c.country_code and r.posted_month = c.posted_month
)
select
    country_key,
    role_key,
    posted_month,
    postings,
    companies,
    remote_share,
    salary_observations,
    country_total_postings,
    country_tech_postings,
    case when country_total_postings > 0
        then round(country_tech_postings * 1.0 / country_total_postings, 4) end as country_tech_posting_share,
    country_remote_postings,
    round(postings_3m_avg, 1) as postings_3m_avg,
    postings_12m_ago,
    case when postings_12m_ago > 0
        then round(postings * 1.0 / postings_12m_ago - 1, 4) end as yoy_growth
from joined
