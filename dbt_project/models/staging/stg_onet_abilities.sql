{{ config(materialized='view') }}

select
    "O*NET-SOC Code" as onet_soc_code,
    soc_code,
    soc_code_dashed,
    "Element ID" as element_id,
    "Element Name" as element_name,
    "Scale ID" as scale_id,
    cast("Data Value" as double) as data_value,
    cast("N" as double) as n,
    onet_version
from {{ source('bronze', 'onet_abilities') }}
where soc_code is not null
