{{ config(materialized='table') }}

select
    id as source_key,
    id,
    name,
    owner,
    url,
    source_type,
    frequency,
    availability,
    license,
    limitations,
    used_for,
    status
from {{ ref('data_sources') }}
