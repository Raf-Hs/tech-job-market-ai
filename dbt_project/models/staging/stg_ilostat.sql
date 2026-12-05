{{ config(materialized='view') }}

select
    country_iso3,
    source,
    indicator,
    indicator_id,
    sex,
    occupation_group,
    cast(year as integer) as year,
    cast(employment_thousands as double) as employment_thousands,
    observation_status,
    note_classif,
    note_indicator,
    note_source,
    _ingested_at,
    _batch_id
from {{ source('bronze', 'ilostat_employment') }}
where year is not null
