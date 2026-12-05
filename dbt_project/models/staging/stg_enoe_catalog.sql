{{ config(materialized='view') }}

select
    sinco_code,
    sinco_title,
    _ingested_at,
    _batch_id
from {{ source('bronze', 'enoe_occupation_catalog') }}
where sinco_code is not null
