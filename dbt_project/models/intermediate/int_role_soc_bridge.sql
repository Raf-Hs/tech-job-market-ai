{{ config(materialized='table') }}

-- Bridge between the 16-role analytical taxonomy and 6-digit SOC codes.
-- proxy_soc_codes is a semicolon list. A SOC can support more than one role;
-- exposure weights are therefore computed within each role and are not additive
-- across roles. Official employment uses the separate primary-owner seed.

with roles as (
    select
        role_id,
        role_name,
        role_family,
        primary_soc_code,
        proxy_soc_codes,
        is_derived,
        is_tech,
        unnest(string_split(proxy_soc_codes, ';')) as raw_soc_code
    from {{ ref('role_taxonomy') }}
    where proxy_soc_codes is not null and proxy_soc_codes <> ''
),
roles_trimmed as (
    select
        role_id,
        role_name,
        role_family,
        primary_soc_code,
        proxy_soc_codes,
        is_derived,
        is_tech,
        trim(raw_soc_code) as soc_code
    from roles
),
primary_owner as (
    select soc_code, role_id as primary_role_id, role_title as primary_role_title
    from {{ ref('soc_role_primary') }}
),
oews as (
    select
        soc_code,
        max(employment) as employment,
        max(annual_median_wage) as annual_median_wage
    from {{ ref('stg_oews_wide') }}
    group by 1
),
joined as (
    select
        r.role_id,
        r.role_name,
        r.role_family,
        r.is_derived,
        r.is_tech,
        r.soc_code,
        replace(r.soc_code, '-', '') as soc_code_compact,
        r.soc_code = r.primary_soc_code as is_primary_soc,
        case when p.primary_role_id = r.role_id then true else false end as is_primary_owner,
        p.primary_role_id,
        o.employment as soc_employment,
        o.annual_median_wage as soc_median_wage
    from roles_trimmed r
    left join primary_owner p on r.soc_code = p.soc_code
    left join oews o on replace(r.soc_code, '-', '') = o.soc_code
    where r.soc_code is not null and r.soc_code <> ''
)
select
    role_id,
    role_name,
    role_family,
    is_derived,
    is_tech,
    soc_code,
    soc_code_compact,
    is_primary_soc,
    is_primary_owner,
    primary_role_id,
    soc_employment,
    soc_median_wage,
    count(*) over (partition by role_id) as role_soc_count,
    sum(coalesce(soc_employment, 0)) over (partition by role_id) as role_proxy_employment,
    case
        when sum(coalesce(soc_employment, 0)) over (partition by role_id) > 0
            then coalesce(soc_employment, 0) / sum(coalesce(soc_employment, 0)) over (partition by role_id)
        else 1.0 / count(*) over (partition by role_id)
    end as exposure_weight
from joined
