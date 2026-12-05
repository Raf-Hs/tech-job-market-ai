{{ config(materialized='view') }}

select
    country_code,
    country_name,
    indicator_code,
    indicator_name,
    cast(year as integer) as year,
    cast(value as double) as value,
    _ingested_at,
    _batch_id
from {{ source('bronze', 'worldbank_indicators') }}
where country_code is not null and year is not null
