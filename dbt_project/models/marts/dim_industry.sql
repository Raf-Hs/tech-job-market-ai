{{ config(materialized='table') }}

with ces as (
    select distinct
        industry_code,
        industry_name,
        'CES/JOLTS' as industry_source
    from {{ ref('stg_bls_timeseries') }}
    where industry_code is not null
),
aiie as (
    -- Felten's industry file splits a few 4-digit NAICS codes into several
    -- sub-industry rows. Collapse to one row per NAICS code for a clean key.
    select
        naics_code as industry_code,
        min(industry_name) as industry_name,
        avg(aiie) as aiie,
        'Felten AIOE industry' as industry_source
    from {{ ref('stg_felten_aiie') }}
    group by 1
)
select
    'CES:' || industry_code as industry_key,
    industry_code,
    industry_name,
    industry_source,
    cast(null as double) as ai_exposure_index,
    cast(null as double) as ces_employment_thousands
from ces
union all
select
    'AIIE:' || industry_code as industry_key,
    industry_code,
    industry_name,
    industry_source,
    aiie as ai_exposure_index,
    cast(null as double) as ces_employment_thousands
from aiie
