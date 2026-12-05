-- Fails if a posting appears more than once in the salary fact.
-- The fact grain is one row per posting, so a join fan-out (for example a
-- duplicated currency row) is a data error.
select
    salary_observation_key,
    count(*) as row_count
from {{ ref('fct_salary_observations') }}
group by 1
having count(*) > 1
