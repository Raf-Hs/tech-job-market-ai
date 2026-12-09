{{ config(materialized='table') }}

-- Latest available value per country and World Bank indicator.
-- Values are official harmonised indicators; missing years are not imputed.
-- ratio_to_us compares each country with the United States in the same year
-- (null when the US value is missing or zero).

with wb as (
    select country_code, country_name, indicator_code, indicator_name, year, value
    from {{ ref('stg_worldbank') }}
    where value is not null
),
latest as (
    select country_code, indicator_code, max(year) as year
    from wb
    group by 1, 2
),
current as (
    select
        w.country_code,
        w.country_name,
        w.indicator_code,
        w.indicator_name,
        w.year,
        w.value
    from wb w
    inner join latest l
        on w.country_code = l.country_code
        and w.indicator_code = l.indicator_code
        and w.year = l.year
),
ranked as (
    select
        *,
        rank() over (partition by indicator_code order by value desc) as rank_desc,
        round(
            value / nullif(
                max(case when country_code = 'USA' then value end)
                    over (partition by indicator_code), 0
            ), 4) as ratio_to_us
    from current
)
select
    c.country_code as country_key,
    r.country_code as country_iso3,
    r.country_name,
    r.indicator_code,
    r.indicator_name,
    r.year,
    r.value,
    r.rank_desc,
    r.ratio_to_us,
    r.indicator_code in (
        'GB.XPD.RSDV.GD.ZS', 'SP.POP.SCIE.RD.P6', 'SE.TER.ENRR',
        'IT.NET.USER.ZS', 'IT.NET.BBND.P2', 'TX.VAL.TECH.MF.ZS'
    ) as is_readiness_component
from ranked r
left join {{ ref('countries') }} c on r.country_code = c.iso3
