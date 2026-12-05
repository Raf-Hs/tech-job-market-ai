{{ config(materialized='view') }}

with unioned as (
    select posting_id, skill_id, _source_id as source, _ingested_at, _batch_id
    from {{ source('bronze', 'remotive_posting_skills') }}
    union all
    select posting_id, skill_id, _source_id as source, _ingested_at, _batch_id
    from {{ source('bronze', 'arbeitnow_posting_skills') }}
    union all
    select posting_id, skill_id, _source_id as source, _ingested_at, _batch_id
    from {{ source('bronze', 'remoteok_posting_skills') }}
    union all
    select posting_id, skill_id, _source_id as source, _ingested_at, _batch_id
    from {{ source('bronze', 'jobicy_posting_skills') }}
    union all
    select posting_id, skill_id, _source_id as source, _ingested_at, _batch_id
    from {{ source('bronze', 'himalayas_posting_skills') }}
    union all
    select posting_id, skill_id, _source_id as source, _ingested_at, _batch_id
    from {{ source('bronze', 'hackernews_posting_skills') }}
)
select distinct
    posting_id,
    skill_id,
    source,
    _ingested_at,
    _batch_id
from unioned
where posting_id is not null and skill_id is not null
