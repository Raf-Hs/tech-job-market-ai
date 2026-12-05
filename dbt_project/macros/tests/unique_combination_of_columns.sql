{% test unique_combination_of_columns(model, combination_of_columns) %}

-- Generic test: fails when a combination of columns is not unique.
-- Useful for composite fact grains where a surrogate key is absent.

select
    {{ combination_of_columns | join(', ') }},
    count(*) as row_count
from {{ model }}
group by {{ combination_of_columns | join(', ') }}
having count(*) > 1

{% endtest %}
