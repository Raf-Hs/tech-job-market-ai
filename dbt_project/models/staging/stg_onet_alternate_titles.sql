{{ config(materialized='view') }}

select
    "O*NET-SOC Code" as onet_soc_code,
    soc_code,
    soc_code_dashed,
    "Alternate Title" as alternate_title,
    "Short Title" as short_title,
    "Source(s)" as sources,
    onet_version,
    _ingested_at,
    _batch_id
from {{ source('bronze', 'onet_alternate_titles') }}
where soc_code is not null
