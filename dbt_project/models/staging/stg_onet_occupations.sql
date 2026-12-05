{{ config(materialized='view') }}

select
    "O*NET-SOC Code" as onet_soc_code,
    soc_code,
    soc_code_dashed,
    "Title" as occupation_title,
    "Description" as description,
    onet_version,
    _ingested_at,
    _batch_id
from {{ source('bronze', 'onet_occupations') }}
