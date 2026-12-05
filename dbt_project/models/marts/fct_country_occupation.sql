{{ config(materialized='table') }}

with base as (
    select * from {{ ref('int_ilostat_occupation') }}
),
totals as (
    select country_code, year, max(case when is_total then employment_thousands end) as total_employment_thousands
    from base
    group by 1, 2
)
select
    b.country_code as country_key,
    b.country_iso3,
    b.country_name,
    b.year,
    b.occupation_group,
    b.occupation_group_label,
    b.is_total,
    b.employment_thousands,
    case when t.total_employment_thousands > 0
        then round(b.employment_thousands / t.total_employment_thousands, 4) end as employment_share
from base b
left join totals t on b.country_code = t.country_code and b.year = t.year
