{% test null_share_below(model, column_name, max_share=0.0) %}

-- Generic test: fails when the share of nulls in a column exceeds max_share.
-- Unlike not_null, it allows a documented tolerance and reports diagnostics.

with summary as (
    select
        count(*) as row_count,
        sum(case when {{ column_name }} is null then 1 else 0 end) as null_count
    from {{ model }}
)
select
    '{{ column_name }}' as column_name,
    row_count,
    null_count,
    null_count * 1.0 / nullif(row_count, 0) as null_share,
    {{ max_share }} as max_share
from summary
where row_count > 0
  and null_count * 1.0 / row_count > {{ max_share }}

{% endtest %}
