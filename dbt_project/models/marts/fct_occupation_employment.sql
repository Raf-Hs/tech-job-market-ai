{{ config(materialized='table') }}

select
    occupation_key,
    soc_code,
    role_id,
    occupation_title,
    is_tech_soc,
    oews_employment_2025,
    oews_annual_median_wage,
    oews_annual_mean_wage,
    annual_p10_wage,
    annual_p90_wage,
    location_quotient,
    projected_employment_2025,
    projected_employment_2035,
    projected_employment_change,
    projected_change_pct,
    projected_annual_openings,
    projected_median_annual_wage
from {{ ref('dim_occupation') }}
