{{ config(materialized='table') }}

with wb as (
    select country_code, country_name, indicator_code, year, value
    from {{ ref('stg_worldbank') }}
),
pivoted as (
    select
        country_code,
        country_name,
        year,
        max(case when indicator_code = 'PA.NUS.FCRF' then value end) as exchange_rate_lcu_per_usd,
        max(case when indicator_code = 'PA.NUS.PPP' then value end) as ppp_conversion_factor,
        max(case when indicator_code = 'NY.GDP.MKTP.PP.CD' then value end) as gdp_ppp_current_intl,
        max(case when indicator_code = 'NY.GDP.PCAP.CD' then value end) as gdp_per_capita_usd,
        max(case when indicator_code = 'SL.TLF.CACT.ZS' then value end) as labor_force_participation_pct,
        max(case when indicator_code = 'SL.UEM.TOTL.ZS' then value end) as unemployment_pct,
        max(case when indicator_code = 'IT.NET.USER.ZS' then value end) as internet_users_pct,
        max(case when indicator_code = 'NE.GDI.TOTL.ZS' then value end) as gross_capital_formation_pct_gdp,
        max(case when indicator_code = 'SE.TER.ENRR' then value end) as tertiary_enrollment_pct,
        max(case when indicator_code = 'NV.IND.TOTL.ZS' then value end) as industry_value_added_pct_gdp,
        max(case when indicator_code = 'GB.XPD.RSDV.GD.ZS' then value end) as rd_expenditure_pct_gdp,
        max(case when indicator_code = 'SP.POP.TOTL' then value end) as population
    from wb
    group by 1, 2, 3
)
select
    p.*,
    c.country_code as country_code_iso2,
    c.region,
    c.income_group,
    c.currency,
    c.is_primary_market
from pivoted p
left join {{ ref('countries') }} c on p.country_code = c.iso3
