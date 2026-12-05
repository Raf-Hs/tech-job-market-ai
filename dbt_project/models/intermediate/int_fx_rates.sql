{{ config(materialized='table') }}

-- One row per currency. The World Bank annual average exchange rate is taken
-- from the latest available year. USD is added only when the macro data does
-- not already contain it: a duplicate USD row would fan out every join on
-- currency and multiply USD salary observations.

with latest as (
    select
        currency,
        exchange_rate_lcu_per_usd,
        year
    from {{ ref('int_country_macro') }}
    where exchange_rate_lcu_per_usd is not null
    qualify row_number() over (partition by currency order by year desc) = 1
)
select
    currency,
    exchange_rate_lcu_per_usd as lcu_per_usd,
    year as rate_year
from latest
union all
select 'USD', 1.0, null
where not exists (select 1 from latest where currency = 'USD')
