{{ config(materialized='table') }}

with model_checks as (
    select
        'fct_role_demand' as dataset,
        'row_count' as check_name,
        count(*) as rows_checked,
        0 as issues,
        'pass' as status,
        'Fact rows by role, country and month.' as details
    from {{ ref('fct_role_demand') }}
    union all
    select 'fct_role_demand', 'duplicate_keys',
        count(*),
        count(*) - count(distinct concat_ws('|', cast(date_key as varchar), country_key, role_key)),
        case when count(*) = count(distinct concat_ws('|', cast(date_key as varchar), country_key, role_key)) then 'pass' else 'fail' end,
        'Grain is date_key + country_key + role_key.'
    from {{ ref('fct_role_demand') }}
    union all
    select 'fct_skill_demand', 'row_count', count(*), 0, 'pass', 'Fact rows by date, country, role and skill.'
    from {{ ref('fct_skill_demand') }}
    union all
    select 'fct_skill_demand', 'duplicate_keys',
        count(*),
        count(*) - count(distinct concat_ws('|', cast(date_key as varchar), country_key, role_key, skill_key)),
        case when count(*) = count(distinct concat_ws('|', cast(date_key as varchar), country_key, role_key, skill_key)) then 'pass' else 'fail' end,
        'Grain is date_key + country_key + role_key + skill_key.'
    from {{ ref('fct_skill_demand') }}
    union all
    select 'fct_labor_market_monthly', 'row_count', count(*), 0, 'pass', 'Monthly CES/JOLTS observations.'
    from {{ ref('fct_labor_market_monthly') }}
    union all
    select 'fct_labor_market_monthly', 'duplicate_keys',
        count(*),
        count(*) - count(distinct concat_ws('|', series_key, cast(date_key as varchar))),
        case when count(*) = count(distinct concat_ws('|', series_key, cast(date_key as varchar))) then 'pass' else 'fail' end,
        'Grain is series_key + date_key.'
    from {{ ref('fct_labor_market_monthly') }}
    union all
    select 'fct_occupation_employment', 'row_count', count(*), 0, 'pass', 'One row per SOC.'
    from {{ ref('fct_occupation_employment') }}
    union all
    select 'fct_occupation_employment', 'duplicate_keys',
        count(*),
        count(*) - count(distinct occupation_key),
        case when count(*) = count(distinct occupation_key) then 'pass' else 'fail' end,
        'Grain is occupation_key.'
    from {{ ref('fct_occupation_employment') }}
    union all
    select 'fct_salary_observations', 'row_count', count(*), 0, 'pass', 'Posting-level explicit salary observations.'
    from {{ ref('fct_salary_observations') }}
    union all
    select 'fct_mexico_employment', 'row_count', count(*), 0, 'pass', 'ENOE role-level employment and income.'
    from {{ ref('fct_mexico_employment') }}
    union all
    select 'fct_country_context', 'row_count', count(*), 0, 'pass', 'World Bank country-year indicators.'
    from {{ ref('fct_country_context') }}
    union all
    select 'dim_occupation', 'row_count', count(*), 0, 'pass', 'Occupation dimension including all OEWS SOCs.'
    from {{ ref('dim_occupation') }}
    union all
    select 'dim_role', 'row_count', count(*), 0, 'pass', 'Analytical role dimension.'
    from {{ ref('dim_role') }}
    union all
    select 'fct_role_demand', 'null_keys',
        count(*),
        sum(case when date_key is null or country_key is null or role_key is null then 1 else 0 end),
        case when sum(case when date_key is null or country_key is null or role_key is null then 1 else 0 end) = 0 then 'pass' else 'fail' end,
        'Null values in any fact key.'
    from {{ ref('fct_role_demand') }}
    union all
    select 'fct_skill_demand', 'null_keys',
        count(*),
        sum(case when date_key is null or country_key is null or role_key is null or skill_key is null then 1 else 0 end),
        case when sum(case when date_key is null or country_key is null or role_key is null or skill_key is null then 1 else 0 end) = 0 then 'pass' else 'fail' end,
        'Null values in any fact key.'
    from {{ ref('fct_skill_demand') }}
    union all
    select 'stg_postings', 'null_posted_date',
        count(*),
        sum(case when posted_date is null then 1 else 0 end),
        case when sum(case when posted_date is null then 1 else 0 end) * 1.0 / count(*) < 0.05 then 'pass' else 'warn' end,
        'Share of postings without a usable date must stay below 5%.'
    from {{ ref('stg_postings') }}
    union all
    select 'mart_role_ai_exposure', 'exposure_coverage',
        count(*),
        sum(case when overall_exposure_index is null then 1 else 0 end),
        case when sum(case when overall_exposure_index is null then 1 else 0 end) = 0 then 'pass' else 'warn' end,
        'Technology roles without an exposure index.'
    from {{ ref('mart_role_ai_exposure') }}
    union all
    select 'stg_postings', 'salary_coverage',
        sum(case when is_tech then 1 else 0 end),
        sum(case when is_tech and annual_salary_min is null then 1 else 0 end),
        'info',
        'Technology postings without an explicit salary; salary findings are therefore a non-random subset.'
    from {{ ref('stg_postings') }}
    union all
    select 'fct_salary_observations', 'implausible_salary_share',
        count(*),
        sum(case when not is_plausible then 1 else 0 end),
        case when sum(case when not is_plausible then 1 else 0 end) * 1.0 / count(*) < 0.25
            then 'pass' else 'warn' end,
        'Share of explicit salaries outside the 5k-1.5M USD plausibility bounds.'
    from {{ ref('fct_salary_observations') }}
    union all
    select 'fct_job_postings', 'duplicate_postings',
        count(*),
        count(*) - count(distinct posting_key),
        case when count(*) = count(distinct posting_key) then 'pass' else 'fail' end,
        'Grain is posting_key.'
    from {{ ref('fct_job_postings') }}
    union all
    select 'mart_role_ai_exposure', 'missing_exposure',
        count(*),
        sum(case when overall_exposure_index is null then 1 else 0 end),
        case when sum(case when overall_exposure_index is null then 1 else 0 end) = 0
            then 'pass' else 'warn' end,
        'Technology roles without an overall exposure index.'
    from {{ ref('mart_role_ai_exposure') }}
    union all
    select 'mart_role_ai_exposure', 'missing_augmentation',
        count(*),
        sum(case when augmentation_index is null then 1 else 0 end),
        case when sum(case when augmentation_index is null then 1 else 0 end) = 0
            then 'pass' else 'warn' end,
        'Technology roles without an augmentation index.'
    from {{ ref('mart_role_ai_exposure') }}
    union all
    select 'mart_country_comparison', 'countries_without_postings',
        count(*),
        sum(case when postings_last_12_months = 0 then 1 else 0 end),
        'info',
        'Countries with no identifiable posting in the latest 12 months; comparison relies on official data for them.'
    from {{ ref('mart_country_comparison') }}
),
freshness as (
    select 'stg_postings' as dataset, 'bronze_freshness' as check_name,
        count(*) as rows_checked, 0 as issues, 'info' as status,
        'Latest ingestion ' || cast(max(cast(_ingested_at as timestamp)) as varchar) as details
    from {{ ref('stg_postings') }}
    union all
    select 'stg_oews_wide', 'bronze_freshness', count(*), 0, 'info',
        'Latest ingestion ' || cast(max(cast(_ingested_at as timestamp)) as varchar)
    from {{ ref('stg_oews_wide') }}
    union all
    select 'stg_projections', 'bronze_freshness', count(*), 0, 'info',
        'Latest ingestion ' || cast(max(cast(_ingested_at as timestamp)) as varchar)
    from {{ ref('stg_projections') }}
    union all
    select 'stg_onet_tasks', 'bronze_freshness', count(*), 0, 'info',
        'Latest ingestion ' || cast(max(cast(_ingested_at as timestamp)) as varchar)
    from {{ ref('stg_onet_tasks') }}
    union all
    select 'stg_enoe_occupation', 'bronze_freshness', count(*), 0, 'info',
        'Latest ingestion ' || cast(max(cast(_ingested_at as timestamp)) as varchar)
    from {{ ref('stg_enoe_occupation') }}
    union all
    select 'stg_worldbank', 'bronze_freshness', count(*), 0, 'info',
        'Latest ingestion ' || cast(max(cast(_ingested_at as timestamp)) as varchar)
    from {{ ref('stg_worldbank') }}
)
select
    row_number() over (order by dataset, check_name) as check_id,
    dataset,
    check_name,
    rows_checked,
    issues,
    case when rows_checked > 0 then round(issues * 1.0 / rows_checked, 6) else null end as issue_rate,
    status,
    details,
    current_timestamp as checked_at
from (
    select * from model_checks
    union all
    select * from freshness
) checks
