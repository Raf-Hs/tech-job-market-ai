{{ config(materialized='table') }}

with crosswalk as (
    select sinco_code, role_id, is_tech
    from {{ ref('mexico_sinco_crosswalk') }}
),
states as (
    select * from {{ ref('stg_enoe_state') }}
),
state_names as (
    select cve_ent, state_name, region from {{ ref('mexico_states') }}
),
joined as (
    select
        c.role_id,
        c.is_tech,
        s.cve_ent,
        sn.state_name,
        sn.region,
        s.sinco_code,
        s.period,
        s.employed,
        s.monthly_income_median_mxn,
        s.sample_persons
    from crosswalk c
    inner join states s on c.sinco_code = s.sinco_code
    left join state_names sn on s.cve_ent = sn.cve_ent
)
select
    role_id,
    is_tech,
    cve_ent,
    state_name,
    region,
    period,
    count(distinct sinco_code) as sinco_code_count,
    sum(employed) as employed,
    round(
        sum(employed * monthly_income_median_mxn) / nullif(sum(case when monthly_income_median_mxn is not null then employed end), 0)
    , 0) as weighted_median_income_mxn,
    sum(sample_persons) as sample_persons
from joined
group by 1, 2, 3, 4, 5, 6
