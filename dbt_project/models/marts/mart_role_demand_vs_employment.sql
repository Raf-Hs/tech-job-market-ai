{{ config(materialized='table') }}

-- Posting demand versus official employment by role.
--
-- posting_share / employment_share (demand_concentration) > 1 means the role
-- attracts more posting demand than its current official employment share.
-- Roles without a dedicated SOC have null official employment and are kept
-- with posting-only information instead of an invented denominator.

with roles as (
    select * from {{ ref('dim_role') }} where is_tech
),
postings as (
    select
        d.role_id,
        sum(d.postings) as postings_last_12m
    from {{ ref('int_role_demand') }} d
    where d.posted_month >= (
        select max(posted_month) - interval 11 month from {{ ref('int_role_demand') }}
    )
    group by 1
),
posting_totals as (
    select sum(postings_last_12m) as total_postings from postings
),
employment_totals as (
    select sum(official_employment_2025) as total_employment
    from roles where official_employment_2025 is not null
),
joined as (
    select
        r.role_id,
        r.role_name,
        r.role_family,
        r.is_derived,
        r.official_measurement,
        r.official_employment_2025,
        r.official_median_wage_usd,
        r.projected_change_pct,
        r.overall_exposure_index,
        r.automation_index,
        r.augmentation_index,
        coalesce(p.postings_last_12m, 0) as postings_last_12m,
        pt.total_postings,
        et.total_employment
    from roles r
    left join postings p on r.role_id = p.role_id
    cross join posting_totals pt
    cross join employment_totals et
)
select
    role_id,
    role_name,
    role_family,
    is_derived,
    official_measurement,
    official_employment_2025,
    postings_last_12m,
    round(postings_last_12m * 1000.0 / nullif(official_employment_2025, 0), 2) as postings_per_1000_workers,
    round(official_employment_2025 / nullif(total_employment, 0), 4) as employment_share,
    round(postings_last_12m / nullif(total_postings, 0), 4) as posting_share,
    round(
        (postings_last_12m / nullif(total_postings, 0))
        / nullif(official_employment_2025 / nullif(total_employment, 0), 0)
    , 3) as demand_concentration,
    official_median_wage_usd,
    projected_change_pct,
    overall_exposure_index,
    automation_index,
    augmentation_index
from joined
