-- Fails if the role-demand fact grain is not unique.
select
    date_key,
    country_key,
    role_key,
    count(*) as row_count
from {{ ref('fct_role_demand') }}
group by 1, 2, 3
having count(*) > 1
