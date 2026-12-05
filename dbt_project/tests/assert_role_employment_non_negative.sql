-- Fails if a role reports negative official employment or openings.
select
    role_id,
    official_employment_2025,
    projected_annual_openings
from {{ ref('int_role_official') }}
where official_employment_2025 < 0
   or projected_annual_openings < 0
