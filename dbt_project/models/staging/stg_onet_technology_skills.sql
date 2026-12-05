{{ config(materialized='view') }}

select
    "O*NET-SOC Code" as onet_soc_code,
    soc_code,
    soc_code_dashed,
    "Example" as example,
    "Commodity Code" as commodity_code,
    "Commodity Title" as commodity_title,
    hot_technology,
    in_demand,
    onet_version,
    _ingested_at,
    _batch_id
from {{ source('bronze', 'onet_technology_skills') }}
where soc_code is not null
