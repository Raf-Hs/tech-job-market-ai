-- Fails if an annualised salary is negative or its range is inverted.
select
    posting_key,
    annual_salary_min,
    annual_salary_max
from {{ ref('fct_job_postings') }}
where annual_salary_min is not null
  and (
      annual_salary_min < 0
      or annual_salary_max < annual_salary_min
  )
