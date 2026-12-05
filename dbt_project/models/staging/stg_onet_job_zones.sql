{{ config(materialized='view') }}

select
    "O*NET-SOC Code" as onet_soc_code,
    soc_code,
    soc_code_dashed,
    cast("Job Zone" as integer) as job_zone,
    onet_version,
    _ingested_at,
    _batch_id
from {{ source('bronze', 'onet_job_zones') }}
where soc_code is not null
