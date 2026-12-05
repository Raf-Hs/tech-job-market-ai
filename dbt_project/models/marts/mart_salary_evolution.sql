{{ config(materialized='table') }}

-- Salary evolution by role and year from explicitly disclosed postings.
-- Only plausible observations are used; the sample is self-selected.

with observations as (
    select
        role_key,
        cast(year(posted_date) as integer) as salary_year,
        annual_salary_midpoint_usd
    from {{ ref('fct_salary_observations') }}
    where is_plausible and posted_date is not null
),
aggregated as (
    select
        role_key,
        salary_year,
        count(*) as observations,
        round(median(annual_salary_midpoint_usd)) as median_salary_usd,
        round(quantile_cont(annual_salary_midpoint_usd, 0.25)) as p25_salary_usd,
        round(quantile_cont(annual_salary_midpoint_usd, 0.75)) as p75_salary_usd
    from observations
    group by 1, 2
)
select
    role_key,
    salary_year,
    observations,
    median_salary_usd,
    p25_salary_usd,
    p75_salary_usd,
    lag(median_salary_usd) over (partition by role_key order by salary_year) as prior_median_salary_usd,
    lag(observations) over (partition by role_key order by salary_year) as prior_observations,
    case when observations >= 20
          and lag(observations) over (partition by role_key order by salary_year) >= 20
        then round(median_salary_usd * 1.0
            / nullif(lag(median_salary_usd) over (partition by role_key order by salary_year), 0) - 1
        , 4) end as yoy_change
from aggregated
