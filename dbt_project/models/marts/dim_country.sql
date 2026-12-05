{{ config(materialized='table') }}

with countries as (
    select * from {{ ref('countries') }}
),
latest_macro as (
    select *
    from {{ ref('int_country_macro') }}
    qualify row_number() over (partition by country_code order by year desc) = 1
)
select
    c.country_code,
    c.iso3,
    c.country_name,
    c.region,
    c.currency,
    c.income_group,
    c.is_primary_market,
    c.notes,
    m.year as latest_macro_year,
    m.exchange_rate_lcu_per_usd,
    m.gdp_per_capita_usd,
    m.unemployment_pct,
    m.labor_force_participation_pct,
    m.internet_users_pct,
    m.rd_expenditure_pct_gdp,
    m.population
from countries c
left join latest_macro m on c.iso3 = m.country_code
