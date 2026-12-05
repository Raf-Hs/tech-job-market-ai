{{ config(materialized='view') }}

select
    cast(soc_code as varchar) as soc_code,
    soc_code_dashed,
    occupation_title,
    occupation_level,
    cast(year as integer) as year,
    cast(employment as double) as employment,
    cast(employment_rse as double) as employment_rse,
    cast(annual_mean_wage as double) as annual_mean_wage,
    cast(annual_median_wage as double) as annual_median_wage,
    cast(hourly_mean_wage as double) as hourly_mean_wage,
    cast(hourly_median_wage as double) as hourly_median_wage,
    cast(annual_p10_wage as double) as annual_p10_wage,
    cast(annual_p25_wage as double) as annual_p25_wage,
    cast(annual_p75_wage as double) as annual_p75_wage,
    cast(annual_p90_wage as double) as annual_p90_wage,
    cast(employment_per_1000_jobs as double) as employment_per_1000_jobs,
    cast(location_quotient as double) as location_quotient,
    (soc_code like '15%' or soc_code = '113021') as is_tech_soc,
    _ingested_at,
    _batch_id
from {{ source('bronze', 'oews_wide') }}
where soc_code is not null
