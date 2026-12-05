-- Cross-table reconciliation: role official employment must equal the OEWS
-- employment of the primary-owned technology SOCs. This proves the role
-- aggregation neither double counts nor loses workers.

with role_total as (
    select sum(official_employment_2025) as total
    from {{ ref('dim_role') }}
    where is_tech
),
soc_total as (
    select sum(o.oews_employment_2025) as total
    from {{ ref('dim_occupation') }} o
    inner join {{ ref('soc_role_primary') }} p on o.soc_code_dashed = p.soc_code
    inner join {{ ref('role_taxonomy') }} r on p.role_id = r.role_id
    where r.is_tech
)
select
    role_total.total as role_total,
    soc_total.total as soc_total
from role_total
cross join soc_total
where abs(coalesce(role_total.total, 0) - coalesce(soc_total.total, 0)) > 0.5
