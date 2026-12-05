-- Referential integrity across facts: every salary observation must belong to
-- an existing posting. A row returned here is an orphan salary record.

select
    s.salary_observation_key
from {{ ref('fct_salary_observations') }} s
left join {{ ref('fct_job_postings') }} p
    on s.salary_observation_key = p.posting_key
where p.posting_key is null
