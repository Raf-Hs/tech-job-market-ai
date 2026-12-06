{{ config(materialized='table') }}

-- Groups of postings that describe the same opportunity (see
-- int_posting_canonical for the matching rule). Cross-source groups are the
-- candidates for canonical de-duplication; within-source groups are reposts.

with grouped as (
    select
        canonical_key,
        company_norm,
        title_norm,
        country_key,
        date_trunc('month', posted_month) as posted_month,
        count(*) as n_postings,
        sum(case when is_tech then 1 else 0 end) as n_tech_postings,
        count(distinct source_key) as n_sources,
        string_agg(distinct source_key, ', ') as sources,
        count(distinct role_key) as n_roles,
        min(posted_month) as first_month,
        max(posted_month) as last_month,
        min(posting_id) as example_posting_id,
        max(posting_id) as example_posting_id_2
    from {{ ref('int_posting_canonical') }}
    group by 1, 2, 3, 4, 5
    having count(*) > 1
)
select
    *,
    n_sources > 1 as is_cross_source
from grouped
