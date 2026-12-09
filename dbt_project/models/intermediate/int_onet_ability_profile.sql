{{ config(materialized='table') }}

-- SOC-level ability, knowledge and interest profile from O*NET 29.3.
--
-- Abilities and knowledge are rated on a 1-5 importance scale and divided by 5.
-- Interests use the 0-7 OI scale divided by 7 (RIASEC). All features are 0-1.
-- Element IDs are O*NET codes; the names are kept here for auditability:
--   analytical:  Problem Sensitivity, Deductive/Inductive Reasoning,
--                Information Ordering, Mathematical Reasoning
--   communication: Oral Comprehension, Oral Expression
--   technical knowledge: Computers and Electronics, Engineering and Technology,
--                Mathematics
--   people knowledge: Administration and Management, Customer and Personal
--                Service, Psychology

with abilities as (
    select soc_code, element_id, scale_id, avg(data_value) as rating
    from {{ ref('stg_onet_abilities') }}
    where data_value is not null
    group by 1, 2, 3
),
knowledge as (
    select soc_code, element_id, scale_id, avg(data_value) as rating
    from {{ ref('stg_onet_knowledge') }}
    where data_value is not null
    group by 1, 2, 3
),
interests as (
    select soc_code, element_id, scale_id, avg(data_value) as rating
    from {{ ref('stg_onet_interests') }}
    where data_value is not null
    group by 1, 2, 3
),
ability_features as (
    select
        soc_code,
        avg(case when scale_id = 'IM' and element_id in (
            '1.A.1.b.3', '1.A.1.b.4', '1.A.1.b.5', '1.A.1.b.6', '1.A.1.c.1'
        ) then rating / 5.0 end) as analytical_ability,
        avg(case when scale_id = 'IM' and element_id in (
            '1.A.1.a.1', '1.A.1.a.3'
        ) then rating / 5.0 end) as communication_ability
    from abilities
    group by 1
),
knowledge_features as (
    select
        soc_code,
        avg(case when scale_id = 'IM' and element_id in (
            '2.C.3.a', '2.C.3.b', '2.C.4.a'
        ) then rating / 5.0 end) as technical_knowledge,
        avg(case when scale_id = 'IM' and element_id in (
            '2.C.1.a', '2.C.1.e', '2.C.4.e'
        ) then rating / 5.0 end) as people_knowledge
    from knowledge
    group by 1
),
interest_features as (
    select
        soc_code,
        avg(case when scale_id = 'OI' and element_id = '1.B.1.a' then rating / 7.0 end) as realistic_interest,
        avg(case when scale_id = 'OI' and element_id = '1.B.1.b' then rating / 7.0 end) as investigative_interest,
        avg(case when scale_id = 'OI' and element_id = '1.B.1.c' then rating / 7.0 end) as artistic_interest,
        avg(case when scale_id = 'OI' and element_id = '1.B.1.d' then rating / 7.0 end) as social_interest,
        avg(case when scale_id = 'OI' and element_id = '1.B.1.e' then rating / 7.0 end) as enterprising_interest,
        avg(case when scale_id = 'OI' and element_id = '1.B.1.f' then rating / 7.0 end) as conventional_interest
    from interests
    group by 1
),
combined as (
    select
        coalesce(a.soc_code, k.soc_code, i.soc_code) as soc_code,
        a.analytical_ability,
        a.communication_ability,
        k.technical_knowledge,
        k.people_knowledge,
        i.realistic_interest,
        i.investigative_interest,
        i.artistic_interest,
        i.social_interest,
        i.enterprising_interest,
        i.conventional_interest
    from ability_features a
    full outer join knowledge_features k on a.soc_code = k.soc_code
    full outer join interest_features i on coalesce(a.soc_code, k.soc_code) = i.soc_code
)
select
    soc_code,
    round(analytical_ability, 4) as analytical_ability,
    round(communication_ability, 4) as communication_ability,
    round(technical_knowledge, 4) as technical_knowledge,
    round(people_knowledge, 4) as people_knowledge,
    round(realistic_interest, 4) as realistic_interest,
    round(investigative_interest, 4) as investigative_interest,
    round(artistic_interest, 4) as artistic_interest,
    round(social_interest, 4) as social_interest,
    round(enterprising_interest, 4) as enterprising_interest,
    round(conventional_interest, 4) as conventional_interest
from combined
where soc_code is not null
