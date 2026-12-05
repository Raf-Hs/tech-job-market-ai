{{ config(materialized='table') }}

-- Skill co-occurrence across distinct postings.
--
-- For each unordered skill pair (a < b):
--   support    = postings containing both / all postings with any skill
--   confidence = postings containing both / postings containing a
--   lift       = observed pair share / (share a * share b)
--
-- Lift > 1 means the two skills appear together more often than independence
-- would predict. Pairs with fewer than 20 postings are dropped: with small
-- counts, lift is dominated by noise. Posting-level association is not evidence
-- that one skill causes demand for the other.

with posting_skills as (
    select distinct posting_id, skill_id
    from {{ ref('stg_posting_skills') }}
),
skill_totals as (
    select skill_id, count(distinct posting_id) as n_postings
    from posting_skills
    group by 1
),
total_postings as (
    select count(distinct posting_id) as n from posting_skills
),
pairs as (
    select
        a.skill_id as skill_a,
        b.skill_id as skill_b,
        count(distinct a.posting_id) as n_pairs
    from posting_skills a
    inner join posting_skills b
        on a.posting_id = b.posting_id and a.skill_id < b.skill_id
    group by 1, 2
)
select
    p.skill_a,
    sa.skill_name as skill_a_name,
    sa.category as skill_a_category,
    sa.is_ai_related as skill_a_is_ai,
    p.skill_b,
    sb.skill_name as skill_b_name,
    sb.category as skill_b_category,
    sb.is_ai_related as skill_b_is_ai,
    p.n_pairs,
    ta.n_postings as n_postings_a,
    tb.n_postings as n_postings_b,
    t.n as total_postings,
    round(p.n_pairs * 1.0 / nullif(t.n, 0), 4) as support,
    round(p.n_pairs * 1.0 / nullif(ta.n_postings, 0), 4) as confidence_a_to_b,
    round(p.n_pairs * 1.0 / nullif(tb.n_postings, 0), 4) as confidence_b_to_a,
    round(
        (p.n_pairs * 1.0 / nullif(t.n, 0))
        / nullif((ta.n_postings * 1.0 / t.n) * (tb.n_postings * 1.0 / t.n), 0)
    , 3) as lift
from pairs p
inner join skill_totals ta on p.skill_a = ta.skill_id
inner join skill_totals tb on p.skill_b = tb.skill_id
cross join total_postings t
left join {{ ref('dim_skill') }} sa on p.skill_a = sa.skill_id
left join {{ ref('dim_skill') }} sb on p.skill_b = sb.skill_id
where p.n_pairs >= 20
