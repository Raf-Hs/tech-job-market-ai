{{ config(materialized='table') }}

with days as (
    select unnest(
        generate_series(date '2019-01-01', date '2026-12-31', interval 1 day)
    ) as date_day
)
select
    cast(date_day as date) as date_key,
    cast(date_day as date) as date_day,
    cast(year(date_day) as integer) as year,
    cast(quarter(date_day) as integer) as quarter,
    cast(month(date_day) as integer) as month,
    strftime(date_day, '%B') as month_name,
    strftime(date_day, '%Y-%m') as year_month,
    cast(day(date_day) as integer) as day_of_month,
    cast(dayofweek(date_day) as integer) as day_of_week,
    dayofweek(date_day) in (0, 6) as is_weekend
from days
