{{ config(materialized='table') }}

-- Canonical posting identity for duplicate detection across sources.
--
-- Company and title are normalised (lowercase, punctuation removed, common
-- legal suffixes stripped). The canonical key combines company, title, country
-- and posting month: two postings are treated as the same job opportunity when
-- they describe the same employer and title in the same country in the same
-- month. This is deliberately conservative:
--   * a repost in a later month is not merged,
--   * an unknown country ('XX') only matches other unknown-country postings,
--   * the same title at a large employer in different months stays separate.
--
-- The month component is what prevents "Software Engineer" at a big company
-- from collapsing hundreds of genuinely different openings into one group.

with postings as (
    select
        posting_key,
        posting_id,
        source_key,
        source,
        country_key,
        role_key,
        posted_month,
        is_tech,
        is_remote,
        title,
        company,
        description_chars,
        salary_currency,
        salary_period_assumed,
        annual_salary_min,
        annual_salary_max
    from {{ ref('fct_job_postings') }}
),
normalized as (
    select
        *,
        nullif(
            trim(
                regexp_replace(
                    regexp_replace(lower(coalesce(title, '')), '[^a-z0-9]+', ' ', 'g'),
                    ' +', ' ', 'g'
                )
            ),
        '') as title_norm,
        nullif(
            trim(
                regexp_replace(
                    regexp_replace(
                        regexp_replace(
                            regexp_replace(lower(coalesce(company, '')), '[^a-z0-9]+', ' ', 'g'),
                            ' (inc|llc|ltd|limited|corp|corporation|gmbh|ag|sa|bv|plc|co|group)$',
                            '', 'g'
                        ),
                        ' (inc|llc|ltd|limited|corp|corporation|gmbh|ag|sa|bv|plc|co|group)$',
                        '', 'g'
                    ),
                    ' +', ' ', 'g'
                )
            ),
        '') as company_norm
    from postings
),
keyed as (
    select
        *,
        coalesce(company_norm, 'unknown company')
            || '|' || coalesce(title_norm, 'unknown title')
            || '|' || country_key
            || '|' || coalesce(strftime(posted_month, '%Y-%m'), 'unknown') as canonical_key
    from normalized
)
select
    *,
    count(*) over (partition by canonical_key) as duplicate_group_size,
    count(distinct source_key) over (partition by canonical_key) as duplicate_source_count,
    count(distinct country_key) over (partition by canonical_key) as duplicate_country_count,
    row_number() over (partition by canonical_key order by posted_month, posting_id) as duplicate_rank,
    count(*) over (partition by canonical_key) > 1 as is_duplicate,
    count(distinct source_key) over (partition by canonical_key) > 1 as is_cross_source_duplicate
from keyed
