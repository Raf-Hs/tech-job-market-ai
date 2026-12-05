{{ config(materialized='table') }}

with aiie as (
    select
        cast(naics_code as varchar) as naics_code,
        min(industry_name) as industry_name,
        avg(aiie) as aiie
    from {{ ref('stg_felten_aiie') }}
    group by 1
)
select
    'AIIE:' || naics_code as industry_key,
    naics_code,
    industry_name,
    cast(aiie as double) as ai_exposure_index,
    round(percent_rank() over (order by aiie), 4) as ai_exposure_percentile
from aiie
