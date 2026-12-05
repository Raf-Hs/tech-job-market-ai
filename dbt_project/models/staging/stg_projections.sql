{{ config(materialized='view') }}

select
    occupation_code,
    cast(replace(occupation_code, '-', '') as varchar) as soc_code,
    occupation_title,
    cast(employment_2025 as double) as employment_2025,
    cast(employment_2035 as double) as employment_2035,
    cast(employment_change as double) as employment_change,
    cast(employment_percent_change as double) as employment_percent_change,
    cast(annual_openings as double) as annual_openings,
    cast(median_annual_wage_2025 as double) as median_annual_wage_2025,
    cast(projection_base_year as integer) as projection_base_year,
    cast(projection_end_year as integer) as projection_end_year,
    is_tech_soc,
    left(occupation_code, 2) as soc_major_group,
    _ingested_at,
    _batch_id
from {{ source('bronze', 'projections') }}
where occupation_code is not null
