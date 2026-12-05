{{ config(materialized='table') }}

-- Role-level official employment and outlook.
--
-- Only SOCs in soc_role_primary.csv contribute. Each SOC has exactly one
-- primary role, so these figures are additive across roles. Roles without a
-- dedicated SOC (data analyst, ML/AI engineer) are intentionally left null:
-- their demand is measured from postings instead of being fabricated from a
-- shared SOC.

with roles as (
    select role_id, role_name, role_family, is_derived, is_tech
    from {{ ref('role_taxonomy') }}
    where is_tech
),
primary_owner as (
    select soc_code, role_id
    from {{ ref('soc_role_primary') }}
),
oews as (
    select
        soc_code,
        max(employment) as employment,
        max(annual_mean_wage) as annual_mean_wage,
        max(annual_median_wage) as annual_median_wage,
        max(location_quotient) as location_quotient
    from {{ ref('stg_oews_wide') }}
    group by 1
),
projections as (
    select
        replace(occupation_code, '-', '') as soc_code,
        max(employment_2025) as employment_2025,
        max(employment_2035) as employment_2035,
        max(employment_change) as employment_change,
        max(employment_percent_change) as employment_percent_change,
        max(annual_openings) as annual_openings,
        max(median_annual_wage_2025) as median_annual_wage_2025
    from {{ ref('stg_projections') }}
    group by 1
),
joined as (
    select
        r.role_id,
        r.role_name,
        r.role_family,
        r.is_derived,
        r.is_tech,
        p.soc_code,
        o.employment,
        o.annual_mean_wage,
        o.annual_median_wage,
        o.location_quotient,
        pr.employment_2025,
        pr.employment_2035,
        pr.employment_change,
        pr.employment_percent_change,
        pr.annual_openings,
        pr.median_annual_wage_2025
    from roles r
    left join primary_owner p on r.role_id = p.role_id
    left join oews o on replace(p.soc_code, '-', '') = o.soc_code
    left join projections pr on replace(p.soc_code, '-', '') = pr.soc_code
)
select
    role_id,
    role_name,
    role_family,
    is_derived,
    is_tech,
    count(soc_code) as primary_soc_count,
    case when count(soc_code) = 0 then null else sum(coalesce(employment, 0)) end as official_employment_2025,
    case when count(soc_code) = 0 then null else round(
        case when sum(coalesce(employment, 0)) > 0
            then sum(employment * annual_median_wage) / sum(employment) end
    , 0) end as official_median_wage_usd,
    case when count(soc_code) = 0 then null else round(
        case when sum(coalesce(employment, 0)) > 0
            then sum(employment * annual_mean_wage) / sum(employment) end
    , 0) end as official_mean_wage_usd,
    case when count(soc_code) = 0 then null else round(
        case when sum(coalesce(employment, 0)) > 0
            then sum(employment * location_quotient) / sum(employment) end
    , 3) end as official_location_quotient,
    case when count(soc_code) = 0 then null else sum(coalesce(employment_2025, 0)) end as projected_employment_2025,
    case when count(soc_code) = 0 then null else sum(coalesce(employment_2035, 0)) end as projected_employment_2035,
    case when count(soc_code) = 0 then null else sum(coalesce(employment_change, 0)) end as projected_employment_change,
    case when count(soc_code) = 0 then null else round(
        case when sum(coalesce(employment_2025, 0)) > 0
            then sum(coalesce(employment_2035, 0)) / sum(coalesce(employment_2025, 0)) - 1
        end * 100
    , 2) end as projected_change_pct,
    case when count(soc_code) = 0 then null else sum(coalesce(annual_openings, 0)) end as projected_annual_openings,
    case when count(soc_code) = 0 then null else round(
        case when sum(coalesce(employment_2025, 0)) > 0
            then sum(employment_2025 * median_annual_wage_2025) / sum(employment_2025) end
    , 0) end as projected_median_wage_usd,
    case
        when count(soc_code) = 0 then 'not separately measured'
        else 'primary SOC sum'
    end as official_measurement
from joined
group by 1, 2, 3, 4, 5
