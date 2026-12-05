{{ config(materialized='table') }}

with taxonomy as (
    select * from {{ ref('role_taxonomy') }}
),
official as (
    select * from {{ ref('int_role_official') }}
),
exposure as (
    select * from {{ ref('int_role_exposure') }}
),
latest_demand as (
    select
        role_id,
        sum(postings) as postings_last_12_months,
        max(posted_month) as latest_posting_month,
        count(distinct country_code) as posting_countries
    from {{ ref('int_role_demand') }}
    where posted_month >= (
        select max(posted_month) - interval 11 month from {{ ref('int_role_demand') }}
    )
    group by 1
)
select
    t.role_id as role_key,
    t.role_id,
    t.role_name,
    t.role_family,
    t.primary_soc_code,
    t.proxy_soc_codes,
    t.is_derived,
    t.is_tech,
    t.description,
    t.measurement_note,
    o.primary_soc_count,
    o.official_employment_2025,
    o.official_median_wage_usd,
    o.official_mean_wage_usd,
    o.official_location_quotient,
    o.projected_employment_2025,
    o.projected_employment_2035,
    o.projected_change_pct,
    o.projected_annual_openings,
    coalesce(o.official_measurement, 'not applicable') as official_measurement,
    e.soc_count,
    e.overall_exposure_index,
    e.automation_index,
    e.augmentation_index,
    e.human_judgment_index,
    e.exposure_coverage,
    cast(d.postings_last_12_months as bigint) as postings_last_12_months,
    d.latest_posting_month,
    d.posting_countries
from taxonomy t
left join official o on t.role_id = o.role_id
left join exposure e on t.role_id = e.role_id
left join latest_demand d on t.role_id = d.role_id
