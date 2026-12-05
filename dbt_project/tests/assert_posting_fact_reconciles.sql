-- Cross-table reconciliation: the role-demand fact must equal a grouped count
-- of the posting fact for technology postings with a role and a month.
-- Any row returned is a grain or filter mismatch between the two facts.

with role_demand as (
    select country_key, role_key, posted_month, postings
    from {{ ref('fct_role_demand') }}
),
posting_fact as (
    select country_key, role_key, posted_month, count(*) as postings
    from {{ ref('fct_job_postings') }}
    where is_tech and role_key is not null and posted_month is not null
    group by 1, 2, 3
),
mismatches as (
    select 'role_demand_only' as direction, *
    from (
        select * from role_demand
        except
        select * from posting_fact
    )
    union all
    select 'posting_fact_only' as direction, *
    from (
        select * from posting_fact
        except
        select * from role_demand
    )
)
select * from mismatches
