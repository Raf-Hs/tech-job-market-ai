{{ config(materialized='table') }}

with roles as (
    select * from {{ ref('dim_role') }} where is_tech
),
demand_bounds as (
    select max(posted_month) as latest_posting_month from {{ ref('int_role_demand') }}
),
demand as (
    select
        sum(case when d.posted_month >= b.latest_posting_month - interval 11 month then d.postings else 0 end) as tech_postings_last_12m,
        sum(case when d.posted_month between b.latest_posting_month - interval 23 month
                 and b.latest_posting_month - interval 12 month then d.postings else 0 end) as tech_postings_prior_12m
    from {{ ref('int_role_demand') }} d
    cross join demand_bounds b
),
country_demand as (
    select
        sum(case when posted_month >= (select max(posted_month) - interval 11 month from {{ ref('int_country_demand') }})
            then tech_postings else 0 end) as tech_postings,
        sum(case when posted_month >= (select max(posted_month) - interval 11 month from {{ ref('int_country_demand') }})
            then total_postings else 0 end) as total_postings
    from {{ ref('int_country_demand') }}
),
us_official as (
    select
        sum(official_employment_2025) as us_employment,
        sum(projected_employment_2025) as projected_2025,
        sum(projected_employment_2035) as projected_2035,
        sum(projected_annual_openings) as annual_openings
    from roles
    where official_employment_2025 is not null
),
exposure as (
    select
        median(overall_exposure_index) as median_exposure,
        median(automation_index) as median_automation,
        median(augmentation_index) as median_augmentation,
        corr(automation_index, augmentation_index) as automation_augmentation_corr,
        sum(case when overall_exposure_index >= 0.65 then official_employment_2025 else 0 end)
            / nullif(sum(case when overall_exposure_index >= 0.65 then official_employment_2025 else 0 end)
                     + sum(case when overall_exposure_index < 0.65 then official_employment_2025 else 0 end), 0) as high_exposure_employment_share
    from roles
),
top_exposure as (
    select role_name from roles where overall_exposure_index is not null
    qualify row_number() over (order by overall_exposure_index desc) = 1
),
top_automation as (
    select role_name from roles where automation_index is not null
    qualify row_number() over (order by automation_index desc) = 1
),
top_augmentation as (
    select role_name from roles where augmentation_index is not null
    qualify row_number() over (order by augmentation_index desc) = 1
),
ai_skill as (
    -- Aggregate across countries on distinct postings, and compare the two
    -- most recent complete calendar years (the current year is partial).
    with totals as (
        select
            year,
            sum(ai_skill_postings) as ai_postings,
            sum(tech_postings) as tech_postings
        from {{ ref('mart_ai_skill_adoption') }}
        where not is_partial_year
        group by 1
    )
    select
        max(case when year = (select max(year) from totals) then ai_postings * 1.0 / tech_postings end) as latest_share,
        max(case when year = (select max(year) - 1 from totals) then ai_postings * 1.0 / tech_postings end) as prior_share
    from totals
),
ai_postings as (
    select distinct ps.posting_id
    from {{ ref('stg_posting_skills') }} ps
    inner join {{ ref('skills') }} s on ps.skill_id = s.skill_id
    where s.is_ai_related
),
salary as (
    select
        median(case when a.posting_id is not null then s.annual_salary_midpoint_usd end) as ai_salary,
        median(case when a.posting_id is null then s.annual_salary_midpoint_usd end) as non_ai_salary,
        count(*) as observations
    from {{ ref('fct_salary_observations') }} s
    left join ai_postings a on s.salary_observation_key = a.posting_id
    where s.is_plausible
      and s.posted_month >= (select max(posted_month) - interval 11 month from {{ ref('fct_salary_observations') }})
),
salary_med as (
    select
        median(s.annual_salary_midpoint_usd) as median_salary_usd
    from {{ ref('fct_salary_observations') }} s
    where s.is_plausible
      and s.posted_month >= (select max(posted_month) - interval 11 month from {{ ref('fct_salary_observations') }})
),
mexico as (
    select
        sum(case when is_tech then employed else 0 end) as mx_tech_employment,
        round(
            sum(case when is_tech then employed * weighted_median_income_mxn else 0 end)
            / nullif(sum(case when is_tech then employed end), 0) * 12.0
            / (select lcu_per_usd from {{ ref('int_fx_rates') }} where currency = 'MXN')
        ) as mx_tech_median_salary_usd
    from {{ ref('fct_mexico_employment') }}
),
sources as (
    select
        count(*) as source_count,
        sum(case when status = 'validated' then 1 else 0 end) as validated_count,
        sum(case when status = 'validated_with_limits' then 1 else 0 end) as limited_count,
        sum(case when status in ('inaccessible', 'not_used') then 1 else 0 end) as excluded_count
    from {{ ref('dim_data_source') }}
),
snapshot as (
    select
        max(cast(_ingested_at as date)) as snapshot_date,
        min(posted_date) as earliest_posting_date,
        max(posted_date) as latest_posting_date
    from {{ ref('stg_postings') }}
),
countries_compared as (
    select count(*) as n from {{ ref('dim_country') }} where country_code <> 'XX'
)
select 'tech_postings_last_12m' as metric_key,
       'Technology postings, latest 12 months' as metric_name,
       cast(d.tech_postings_last_12m as double) as metric_value,
       cast(d.tech_postings_last_12m as varchar) as metric_text,
       'postings' as unit,
       'Distinct technology postings across Remotive, Arbeitnow, Remote OK and Hacker News Who is Hiring.' as description
from demand d
union all
select 'tech_postings_prior_12m', 'Technology postings, prior 12 months',
       cast(d.tech_postings_prior_12m as double), cast(d.tech_postings_prior_12m as varchar), 'postings',
       'Same sources, preceding 12-month window.'
from demand d
union all
select 'tech_postings_yoy_growth', 'Technology posting growth, year over year',
       round(d.tech_postings_last_12m * 1.0 / nullif(d.tech_postings_prior_12m, 0) - 1, 4),
       cast(round((d.tech_postings_last_12m * 1.0 / nullif(d.tech_postings_prior_12m, 0) - 1) * 100, 1) as varchar) || '%',
       'ratio', 'Latest 12 months versus prior 12 months; source mix changes can affect this.'
from demand d
union all
select 'tech_posting_share_latest_12m', 'Technology share of all postings',
       round(cd.tech_postings * 1.0 / nullif(cd.total_postings, 0), 4),
       cast(round(cd.tech_postings * 100.0 / nullif(cd.total_postings, 0), 1) as varchar) || '%',
       'ratio', 'Technology postings divided by all postings in the latest 12 months.'
from country_demand cd
union all
select 'roles_analyzed', 'Technology roles in taxonomy',
       cast(count(*) as double), cast(count(*) as varchar), 'roles',
       'The analytical taxonomy contains 16 roles; 14 are technology roles.'
from roles
union all
select 'median_role_ai_exposure', 'Median role AI exposure index',
       round(e.median_exposure, 4), cast(round(e.median_exposure, 3) as varchar), 'index 0-1',
       'Median of the role-level blended Eloundou/Felten exposure index.'
from exposure e
union all
select 'median_role_automation', 'Median role automation index',
       round(e.median_automation, 4), cast(round(e.median_automation, 3) as varchar), 'index 0-1',
       'Median of the role-level automation index (direct exposure plus routine task intensity).'
from exposure e
union all
select 'median_role_augmentation', 'Median role augmentation index',
       round(e.median_augmentation, 4), cast(round(e.median_augmentation, 3) as varchar), 'index 0-1',
       'Median of the role-level augmentation index (complementary exposure plus cognitive profile).'
from exposure e
union all
select 'automation_augmentation_corr', 'Correlation of automation and augmentation across roles',
       round(e.automation_augmentation_corr, 4), cast(round(e.automation_augmentation_corr, 3) as varchar), 'correlation',
       'Pearson correlation; high values mean the two constructs move together rather than being opposites.'
from exposure e
union all
select 'high_exposure_employment_share', 'Share of measured technology employment in high-exposure roles',
       round(e.high_exposure_employment_share, 4),
       cast(round(e.high_exposure_employment_share * 100, 1) as varchar) || '%', 'ratio',
       'Employment in roles with exposure index >= 0.65, among roles with a primary SOC and official employment.'
from exposure e
union all
select 'highest_exposure_role', 'Highest-exposure technology role',
       null, te.role_name, 'role', 'Role with the highest blended exposure index.'
from top_exposure te
union all
select 'highest_automation_role', 'Highest-automation technology role',
       null, ta.role_name, 'role', 'Role with the highest automation index.'
from top_automation ta
union all
select 'highest_augmentation_role', 'Highest-augmentation technology role',
       null, tau.role_name, 'role', 'Role with the highest augmentation index.'
from top_augmentation tau
union all
select 'us_primary_tech_employment', 'US technology employment in measured roles',
       cast(o.us_employment as double), cast(cast(o.us_employment as bigint) as varchar), 'workers',
       'Sum of OEWS 2025 employment over SOCs with a single primary role. Excludes roles without a dedicated SOC.'
from us_official o
union all
select 'us_projected_change_pct', 'Projected 2025-2035 change in measured technology employment',
       round(o.projected_2035 / nullif(o.projected_2025, 0) - 1, 4),
       cast(round((o.projected_2035 / nullif(o.projected_2025, 0) - 1) * 100, 1) as varchar) || '%', 'ratio',
       'BLS Employment Projections; model-based scenario, not a forecast.'
from us_official o
union all
select 'us_projected_annual_openings', 'Projected annual openings in measured technology roles',
       cast(o.annual_openings as double), cast(cast(o.annual_openings as bigint) as varchar), 'openings/year',
       'BLS Employment Projections annual openings, including replacement demand.'
from us_official o
union all
select 'ai_skill_posting_share_latest_year', 'Postings mentioning an AI skill, latest full year',
       round(a.latest_share, 4), cast(round(a.latest_share * 100, 1) as varchar) || '%', 'ratio',
       'Share of technology postings mentioning at least one AI-related skill from the curated skill taxonomy.'
from ai_skill a
union all
select 'ai_skill_posting_share_prior_year', 'Postings mentioning an AI skill, prior year',
       round(a.prior_share, 4), cast(round(a.prior_share * 100, 1) as varchar) || '%', 'ratio',
       'Same definition, prior calendar year.'
from ai_skill a
union all
select 'ai_skill_share_change_pp', 'Change in AI-skill posting share',
       round((a.latest_share - a.prior_share) * 100, 2),
       cast(round((a.latest_share - a.prior_share) * 100, 1) as varchar) || ' pp', 'percentage points',
       'Latest year minus prior year in percentage points.'
from ai_skill a
union all
select 'ai_skill_salary_premium', 'Salary premium for postings mentioning AI skills',
       round(s.ai_salary / nullif(s.non_ai_salary, 0) - 1, 4),
       cast(round((s.ai_salary / nullif(s.non_ai_salary, 0) - 1) * 100, 1) as varchar) || '%', 'ratio',
       'Median explicit annual salary in postings with an AI skill versus those without, latest 12 months, converted to USD.'
from salary s
union all
select 'median_tech_salary_usd', 'Median explicit technology posting salary',
       round(sm.median_salary_usd), cast(cast(round(sm.median_salary_usd) as bigint) as varchar), 'USD/year',
       'Median explicit annual salary midpoint, latest 12 months, converted with official exchange rates.'
from salary_med sm
union all
select 'mexico_tech_employment', 'Mexico technology employment in mapped SINCO codes',
       cast(m.mx_tech_employment as double), cast(cast(m.mx_tech_employment as bigint) as varchar), 'workers',
       'ENOE 2026 Q2 employment for SINCO codes mapped to technology roles. Coarse mapping; see methodology.'
from mexico m
union all
select 'mexico_tech_median_salary_usd', 'Mexico technology median monthly income, USD equivalent',
       round(m.mx_tech_median_salary_usd), cast(cast(round(m.mx_tech_median_salary_usd) as bigint) as varchar), 'USD/year',
       'Employment-weighted median monthly income annualised and converted at the official exchange rate.'
from mexico m
union all
select 'countries_compared', 'Countries in the comparison',
       cast(n as double), cast(n as varchar), 'countries', 'US, Mexico, Canada, UK, Germany and India.'
from countries_compared
union all
select 'validated_sources', 'Validated data sources',
       cast(validated_count as double), cast(validated_count as varchar), 'sources',
       'Sources with status validated; excludes inaccessible and rejected sources.'
from sources
union all
select 'limited_sources', 'Sources used with documented limits',
       cast(limited_count as double), cast(limited_count as varchar), 'sources',
       'Sources with validated_with_limits status.'
from sources
union all
select 'excluded_sources', 'Sources excluded from analysis',
       cast(excluded_count as double), cast(excluded_count as varchar), 'sources',
       'Inaccessible or deliberately not used sources, retained in the catalog for transparency.'
from sources
union all
select 'data_snapshot_date', 'Data snapshot date',
       null, cast(snapshot_date as varchar), 'date', 'Maximum ingestion date across posting sources.'
from snapshot
union all
select 'posting_history_start', 'Earliest posting date',
       null, cast(earliest_posting_date as varchar), 'date', 'Earliest posting date in the combined posting data.'
from snapshot
union all
select 'posting_history_end', 'Latest posting date',
       null, cast(latest_posting_date as varchar), 'date', 'Latest posting date in the combined posting data.'
from snapshot
