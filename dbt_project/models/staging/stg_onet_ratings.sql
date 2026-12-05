{{ config(materialized='view') }}

with skills as (
    select 'skills' as domain, "O*NET-SOC Code" as onet_soc_code, soc_code,
           "Element ID" as element_id, "Element Name" as element_name,
           "Scale ID" as scale_id, cast("Data Value" as double) as data_value,
           cast("N" as double) as n, onet_version
    from {{ source('bronze', 'onet_skills') }}
),
activities as (
    select 'work_activities' as domain, "O*NET-SOC Code" as onet_soc_code, soc_code,
           "Element ID" as element_id, "Element Name" as element_name,
           "Scale ID" as scale_id, cast("Data Value" as double) as data_value,
           cast("N" as double) as n, onet_version
    from {{ source('bronze', 'onet_work_activities') }}
),
context as (
    select 'work_context' as domain, "O*NET-SOC Code" as onet_soc_code, soc_code,
           "Element ID" as element_id, "Element Name" as element_name,
           "Scale ID" as scale_id, cast("Data Value" as double) as data_value,
           cast("N" as double) as n, onet_version
    from {{ source('bronze', 'onet_work_context') }}
)
select * from skills
union all
select * from activities
union all
select * from context
