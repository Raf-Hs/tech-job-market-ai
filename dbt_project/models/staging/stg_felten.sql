{{ config(materialized='view') }}

select
    soc_code,
    soc_code_dashed,
    occupation_title,
    cast(aioe as double) as aioe,
    cast(aioe_percentile as double) as aioe_percentile,
    cast(aioe_zscore as double) as aioe_zscore,
    _ingested_at,
    _batch_id
from {{ source('bronze', 'felten_aioe') }}
where soc_code is not null
