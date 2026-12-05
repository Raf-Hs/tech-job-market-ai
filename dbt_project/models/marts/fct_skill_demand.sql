{{ config(materialized='table') }}

select
    cast(s.posted_month as date) as date_key,
    s.country_code as country_key,
    s.role_id as role_key,
    s.skill_id as skill_key,
    s.posted_month,
    s.postings_with_skill,
    s.total_postings,
    s.posting_penetration,
    s.is_ai_related
from {{ ref('int_skill_demand') }} s
