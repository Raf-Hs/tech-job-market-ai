{{ config(materialized='table') }}

with base as (
    select
        role_key,
        country_key,
        source,
        salary_currency,
        cast(year(posted_date) as integer) as salary_year,
        annual_salary_midpoint,
        annual_salary_midpoint_usd
    from {{ ref('fct_salary_observations') }}
    where is_plausible
),
aggregated as (
    select
        role_key,
        country_key,
        source,
        salary_currency,
        salary_year,
        count(*) as observations,
        round(median(annual_salary_midpoint)) as median_salary_local,
        round(quantile_cont(annual_salary_midpoint, 0.25)) as p25_salary_local,
        round(quantile_cont(annual_salary_midpoint, 0.75)) as p75_salary_local,
        round(median(annual_salary_midpoint_usd)) as median_salary_usd,
        round(quantile_cont(annual_salary_midpoint_usd, 0.25)) as p25_salary_usd,
        round(quantile_cont(annual_salary_midpoint_usd, 0.75)) as p75_salary_usd
    from base
    group by 1, 2, 3, 4, 5
)
select * from aggregated
