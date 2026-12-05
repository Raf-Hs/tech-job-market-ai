{{ config(materialized='table') }}

select
    coalesce(country_code_iso2, country_code) as country_key,
    country_code as country_iso3,
    year,
    exchange_rate_lcu_per_usd,
    ppp_conversion_factor,
    gdp_ppp_current_intl,
    gdp_per_capita_usd,
    labor_force_participation_pct,
    unemployment_pct,
    internet_users_pct,
    gross_capital_formation_pct_gdp,
    tertiary_enrollment_pct,
    industry_value_added_pct_gdp,
    rd_expenditure_pct_gdp,
    population
from {{ ref('int_country_macro') }}
