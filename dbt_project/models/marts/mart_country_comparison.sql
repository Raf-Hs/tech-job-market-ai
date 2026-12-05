{{ config(materialized='table') }}

with countries as (
    select * from {{ ref('dim_country') }}
),
latest_macro as (
    select *
    from {{ ref('fct_country_context') }}
    qualify row_number() over (partition by country_key order by year desc) = 1
),
demand as (
    select
        country_code,
        sum(total_postings) as postings_last_12_months,
        sum(tech_postings) as tech_postings_last_12_months,
        sum(remote_postings) as remote_postings_last_12_months,
        sum(tech_salary_observations) as tech_salary_observations
    from {{ ref('int_country_demand') }}
    where posted_month >= (select max(posted_month) - interval 11 month from {{ ref('int_country_demand') }})
    group by 1
),
role_rank as (
    select
        country_code,
        role_id,
        sum(postings) as postings
    from {{ ref('int_role_demand') }}
    where posted_month >= (select max(posted_month) - interval 11 month from {{ ref('int_role_demand') }})
    group by 1, 2
    qualify row_number() over (partition by country_code order by sum(postings) desc) = 1
),
skill_rank as (
    select
        country_key,
        skill_key as skill_id,
        sum(postings_with_skill) as postings
    from {{ ref('fct_skill_demand') }}
    where posted_month >= (select max(posted_month) - interval 11 month from {{ ref('fct_skill_demand') }})
    group by 1, 2
    qualify row_number() over (partition by country_key order by sum(postings_with_skill) desc) = 1
),
salary as (
    select
        s.country_key,
        count(*) as salary_observations,
        round(median(s.annual_salary_midpoint_usd)) as median_salary_usd
    from {{ ref('fct_salary_observations') }} s
    where s.is_plausible
      and s.posted_month >= (select max(posted_month) - interval 11 month from {{ ref('fct_salary_observations') }})
    group by 1
),
-- Country salary medians are only published with at least 10 observations;
-- smaller samples are too noisy to compare across countries.
posting_exposure as (
    select
        d.country_code,
        round(
            sum(d.postings * r.overall_exposure_index) / nullif(sum(case when r.overall_exposure_index is not null then d.postings end), 0)
        , 4) as posting_weighted_ai_exposure,
        round(
            sum(d.postings * r.automation_index) / nullif(sum(case when r.automation_index is not null then d.postings end), 0)
        , 4) as posting_weighted_automation,
        round(
            sum(d.postings * r.augmentation_index) / nullif(sum(case when r.augmentation_index is not null then d.postings end), 0)
        , 4) as posting_weighted_augmentation
    from {{ ref('int_role_demand') }} d
    left join {{ ref('dim_role') }} r on d.role_id = r.role_id
    where d.posted_month >= (select max(posted_month) - interval 11 month from {{ ref('int_role_demand') }})
    group by 1
),
ilostat as (
    select
        country_key,
        year,
        employment_share as professional_employment_share
    from {{ ref('fct_country_occupation') }}
    where occupation_group = 'OCU_ISCO08_2'
    qualify row_number() over (partition by country_key order by year desc) = 1
),
mexico as (
    select
        sum(case when is_tech then employed else 0 end) as mx_tech_employment,
        round(
            sum(case when is_tech then employed * weighted_median_income_mxn else 0 end)
            / nullif(sum(case when is_tech then employed end), 0)
        , 0) as mx_tech_weighted_median_income_mxn
    from {{ ref('fct_mexico_employment') }}
),
mexico_usd as (
    select
        mx.mx_tech_employment,
        mx.mx_tech_weighted_median_income_mxn,
        round(mx.mx_tech_weighted_median_income_mxn * 12.0 / nullif(fx.lcu_per_usd, 0)) as mx_tech_median_income_usd
    from mexico mx
    left join {{ ref('int_fx_rates') }} fx on fx.currency = 'MXN'
)
select
    c.country_code,
    c.country_name,
    c.region,
    c.income_group,
    c.currency,
    c.is_primary_market,
    m.year as macro_year,
    m.gdp_per_capita_usd,
    m.unemployment_pct,
    m.labor_force_participation_pct,
    m.internet_users_pct,
    m.rd_expenditure_pct_gdp,
    m.population,
    i.year as ilostat_year,
    i.professional_employment_share,
    coalesce(d.postings_last_12_months, 0) as postings_last_12_months,
    coalesce(d.tech_postings_last_12_months, 0) as tech_postings_last_12_months,
    case when d.postings_last_12_months > 0
        then round(d.tech_postings_last_12_months * 1.0 / d.postings_last_12_months, 4) end as tech_posting_share,
    case when d.postings_last_12_months > 0
        then round(d.remote_postings_last_12_months * 1.0 / d.postings_last_12_months, 4) end as remote_posting_share,
    s.salary_observations,
    case when s.salary_observations >= 10 then s.median_salary_usd end as median_salary_usd,
    rr.role_id as top_role_id,
    sr.skill_id as top_skill_id,
    pe.posting_weighted_ai_exposure,
    pe.posting_weighted_automation,
    pe.posting_weighted_augmentation,
    case when c.country_code = 'MX' then mx.mx_tech_employment end as mx_tech_employment,
    case when c.country_code = 'MX' then mx.mx_tech_weighted_median_income_mxn end as mx_tech_median_income_mxn,
    case when c.country_code = 'MX' then mx.mx_tech_median_income_usd end as mx_tech_median_income_usd
from countries c
left join latest_macro m on c.country_code = m.country_key
left join demand d on c.country_code = d.country_code
left join salary s on c.country_code = s.country_key
left join role_rank rr on c.country_code = rr.country_code
left join skill_rank sr on c.country_code = sr.country_key
left join posting_exposure pe on c.country_code = pe.country_code
left join ilostat i on c.country_code = i.country_key
left join mexico_usd mx on c.country_code = 'MX'
