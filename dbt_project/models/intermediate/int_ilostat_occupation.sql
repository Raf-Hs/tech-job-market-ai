{{ config(materialized='table') }}

with ilostat as (
    select
        country_iso3,
        year,
        occupation_group,
        employment_thousands
    from {{ ref('stg_ilostat') }}
    where sex = 'SEX_T'
      and occupation_group like 'OCU_ISCO08_%'
),
labeled as (
    select
        i.*,
        c.country_code,
        c.country_name,
        case i.occupation_group
            when 'OCU_ISCO08_0' then '0 Armed forces'
            when 'OCU_ISCO08_1' then '1 Managers'
            when 'OCU_ISCO08_2' then '2 Professionals'
            when 'OCU_ISCO08_3' then '3 Technicians and associate professionals'
            when 'OCU_ISCO08_4' then '4 Clerical support workers'
            when 'OCU_ISCO08_5' then '5 Service and sales workers'
            when 'OCU_ISCO08_6' then '6 Skilled agricultural workers'
            when 'OCU_ISCO08_7' then '7 Craft and related trades workers'
            when 'OCU_ISCO08_8' then '8 Plant and machine operators'
            when 'OCU_ISCO08_9' then '9 Elementary occupations'
            when 'OCU_ISCO08_TOTAL' then 'Total'
            else 'Not classified'
        end as occupation_group_label,
        i.occupation_group = 'OCU_ISCO08_TOTAL' as is_total
    from ilostat i
    left join {{ ref('countries') }} c on i.country_iso3 = c.iso3
)
select * from labeled
