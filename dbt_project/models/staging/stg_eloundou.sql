{{ config(materialized='view') }}

select
    "O*NET-SOC Code" as onet_soc_code,
    soc_code,
    soc_code_dashed,
    "Title" as occupation_title,
    cast(dv_rating_alpha as double) as dv_rating_alpha,
    cast(dv_rating_beta as double) as dv_rating_beta,
    cast(dv_rating_gamma as double) as dv_rating_gamma,
    cast(human_rating_alpha as double) as human_rating_alpha,
    cast(human_rating_beta as double) as human_rating_beta,
    cast(human_rating_gamma as double) as human_rating_gamma,
    cast(direct_exposure_e1 as double) as direct_exposure_e1,
    cast(complementary_exposure_e2 as double) as complementary_exposure_e2,
    eloundou_version,
    _ingested_at,
    _batch_id
from {{ source('bronze', 'eloundou_exposure') }}
where soc_code is not null
