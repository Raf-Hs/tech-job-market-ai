{{ config(materialized='view') }}

with tasks as (
    select
        "O*NET-SOC Code" as onet_soc_code,
        soc_code,
        cast("Task ID" as varchar) as task_id,
        "Task" as task,
        "Task Type" as task_type,
        cast("Incumbents Responding" as double) as incumbents_responding,
        "Date" as task_date,
        "Domain Source" as domain_source,
        false as is_emerging,
        false as is_ai_or_sme_source,
        false as is_new_task,
        onet_version,
        _ingested_at,
        _batch_id
    from {{ source('bronze', 'onet_tasks') }}
),
emerging as (
    select
        "O*NET-SOC Code" as onet_soc_code,
        soc_code,
        cast("Original Task ID" as varchar) as task_id,
        "Task" as task,
        "Category" as task_type,
        cast(null as double) as incumbents_responding,
        "Date" as task_date,
        "Domain Source" as domain_source,
        true as is_emerging,
        is_ai_or_sme_source,
        is_new_task,
        onet_version,
        _ingested_at,
        _batch_id
    from {{ source('bronze', 'onet_emerging_tasks') }}
)
select * from tasks
union all
select * from emerging
