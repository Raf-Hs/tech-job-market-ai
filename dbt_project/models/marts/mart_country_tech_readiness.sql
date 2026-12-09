{{ config(materialized='table') }}

-- Heuristic technology-readiness comparison across the six countries.
--
-- Components (latest available value each):
--   R&D spending, researchers per million, tertiary enrolment, internet users,
--   fixed broadband, high-technology exports.
--
-- tech_readiness_score = mean of the percentile ranks of the available
-- components (equal weights), requiring at least four of six. It is a
-- descriptive ranking of six countries, not an official index, and the
-- equal-weight choice is arbitrary by construction.

with context as (
    select *
    from {{ ref('mart_country_indicator_context') }}
    where is_readiness_component
),
pivoted as (
    select
        country_key,
        max(country_name) as country_name,
        max(case when indicator_code = 'GB.XPD.RSDV.GD.ZS' then value end) as rd_expenditure_pct_gdp,
        max(case when indicator_code = 'SP.POP.SCIE.RD.P6' then value end) as researchers_per_million,
        max(case when indicator_code = 'SE.TER.ENRR' then value end) as tertiary_enrollment_pct,
        max(case when indicator_code = 'IT.NET.USER.ZS' then value end) as internet_users_pct,
        max(case when indicator_code = 'IT.NET.BBND.P2' then value end) as broadband_per_100,
        max(case when indicator_code = 'TX.VAL.TECH.MF.ZS' then value end) as high_tech_exports_pct
    from context
    group by 1
),
percentiles as (
    select
        *,
        percent_rank() over (order by rd_expenditure_pct_gdp) as p_rd,
        percent_rank() over (order by researchers_per_million) as p_researchers,
        percent_rank() over (order by tertiary_enrollment_pct) as p_tertiary,
        percent_rank() over (order by internet_users_pct) as p_internet,
        percent_rank() over (order by broadband_per_100) as p_broadband,
        percent_rank() over (order by high_tech_exports_pct) as p_high_tech
    from pivoted
),
components as (
    select
        *,
        (case when p_rd is not null then 1 else 0 end)
        + (case when p_researchers is not null then 1 else 0 end)
        + (case when p_tertiary is not null then 1 else 0 end)
        + (case when p_internet is not null then 1 else 0 end)
        + (case when p_broadband is not null then 1 else 0 end)
        + (case when p_high_tech is not null then 1 else 0 end) as component_count
    from percentiles
),
scored as (
    select
        *,
        case when component_count >= 4 then round(
            (coalesce(p_rd, 0) + coalesce(p_researchers, 0) + coalesce(p_tertiary, 0)
             + coalesce(p_internet, 0) + coalesce(p_broadband, 0) + coalesce(p_high_tech, 0))
            / component_count
        , 4) end as tech_readiness_score
    from components
)
select
    country_key,
    country_name,
    rd_expenditure_pct_gdp,
    researchers_per_million,
    tertiary_enrollment_pct,
    internet_users_pct,
    broadband_per_100,
    high_tech_exports_pct,
    component_count,
    tech_readiness_score,
    rank() over (order by tech_readiness_score desc nulls last) as tech_readiness_rank
from scored
