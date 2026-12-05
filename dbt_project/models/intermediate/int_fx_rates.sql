{{ config(materialized='table') }}

with latest as (
    select
        currency,
        exchange_rate_lcu_per_usd,
        year,
        row_number() over (partition by currency order by year desc) as rn
    from {{ ref('int_country_macro') }}
    where exchange_rate_lcu_per_usd is not null
)
select
    currency,
    exchange_rate_lcu_per_usd as lcu_per_usd,
    year as rate_year
from latest
where rn = 1
union all
select 'USD', 1.0, null
