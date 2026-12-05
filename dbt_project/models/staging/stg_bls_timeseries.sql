{{ config(materialized='view') }}

with ces as (
    select
        series_id,
        series_title,
        measure,
        unit,
        industry_code,
        industry_name,
        seasonal_adjustment,
        source_dataset,
        cast(year as integer) as year,
        period,
        period_name,
        cast(period_month as integer) as period_month,
        cast(period_date as date) as period_date,
        cast(value as double) as value,
        footnotes,
        _ingested_at,
        _batch_id
    from {{ source('bronze', 'ces_timeseries') }}
),
jolts as (
    select
        series_id,
        series_title,
        measure,
        unit,
        industry_code,
        industry_name,
        seasonal_adjustment,
        source_dataset,
        cast(year as integer) as year,
        period,
        period_name,
        cast(period_month as integer) as period_month,
        cast(period_date as date) as period_date,
        cast(value as double) as value,
        footnotes,
        _ingested_at,
        _batch_id
    from {{ source('bronze', 'jolts_timeseries') }}
)
select * from ces
union all
select * from jolts
