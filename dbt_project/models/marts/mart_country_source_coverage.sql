{{ config(materialized='table') }}

-- Posting coverage by country and source. share_of_source shows which
-- countries a source covers; share_of_country shows which sources dominate a
-- country. Unknown location ('XX') is kept and labelled, never silently dropped.

with postings as (
    select country_key, source_key, is_tech
    from {{ ref('fct_job_postings') }}
),
aggregated as (
    select
        country_key,
        source_key,
        count(*) as postings,
        sum(case when is_tech then 1 else 0 end) as tech_postings
    from postings
    group by 1, 2
)
select
    a.country_key,
    c.country_name,
    a.source_key,
    a.postings,
    a.tech_postings,
    round(a.postings * 1.0 / nullif(sum(a.postings) over (partition by a.source_key), 0), 4) as share_of_source,
    round(a.postings * 1.0 / nullif(sum(a.postings) over (partition by a.country_key), 0), 4) as share_of_country
from aggregated a
left join {{ ref('dim_country') }} c on a.country_key = c.country_code
