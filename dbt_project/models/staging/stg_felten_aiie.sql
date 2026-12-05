{{ config(materialized='view') }}

select
    cast(naics_code as varchar) as naics_code,
    industry_name,
    cast(aiie as double) as aiie,
    _ingested_at,
    _batch_id
from {{ source('bronze', 'felten_aiie_industry') }}
where naics_code is not null
