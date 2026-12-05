{{ config(materialized='table') }}

-- Role momentum: combines observed posting change, the official BLS outlook
-- and the exposure decomposition. The momentum score is a heuristic ranking
-- (50% posting momentum, 50% projected growth), not a forecast.

with roles as (
    select * from {{ ref('dim_role') }} where is_tech
),
demand as (
    select
        d.role_id,
        sum(case when d.posted_month >= b.latest_month - interval 11 month then d.postings else 0 end) as postings_last_12m,
        sum(case when d.posted_month between b.latest_month - interval 23 month
                 and b.latest_month - interval 12 month then d.postings else 0 end) as postings_prior_12m
    from {{ ref('int_role_demand') }} d
    cross join (select max(posted_month) as latest_month from {{ ref('int_role_demand') }}) b
    group by 1
),
joined as (
    select
        r.role_id,
        r.role_name,
        r.role_family,
        d.postings_last_12m,
        d.postings_prior_12m,
        case when d.postings_prior_12m > 0
            then round(d.postings_last_12m * 1.0 / d.postings_prior_12m - 1, 4) end as posting_change,
        r.projected_change_pct,
        r.overall_exposure_index,
        r.automation_index,
        r.augmentation_index
    from roles r
    left join demand d on r.role_id = d.role_id
),
scored as (
    select
        *,
        round(
            0.5 * percent_rank() over (order by coalesce(posting_change, -1))
            + 0.5 * percent_rank() over (order by coalesce(projected_change_pct, -100))
        , 4) as momentum_score
    from joined
)
select
    *,
    case
        when coalesce(posting_change, 0) >= 0 and coalesce(projected_change_pct, 0) >= 0
             and coalesce(augmentation_index, 0) >= coalesce(automation_index, 0)
            then 'Growing and augmenting'
        when coalesce(posting_change, 0) >= 0 and coalesce(projected_change_pct, 0) >= 0
            then 'Growing and automating'
        when coalesce(posting_change, 0) < 0 and coalesce(projected_change_pct, 0) < 0
            then 'Shrinking'
        when coalesce(augmentation_index, 0) >= coalesce(automation_index, 0)
            then 'Mixed but augmenting'
        else 'Mixed and automating'
    end as momentum_quadrant,
    case
        when momentum_score >= 0.75 then 'Strong'
        when momentum_score >= 0.5 then 'Moderate'
        when momentum_score >= 0.25 then 'Weak'
        else 'Lagging'
    end as momentum_band
from scored
