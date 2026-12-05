-- Fails if the unordered skill pair grain is not unique.
select
    skill_a,
    skill_b,
    count(*) as row_count
from {{ ref('mart_skill_cooccurrence') }}
group by 1, 2
having count(*) > 1
