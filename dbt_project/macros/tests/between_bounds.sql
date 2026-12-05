{% test between_bounds(model, column_name, lower=0, upper=1) %}

-- Generic test: fails when a non-null value falls outside [lower, upper].
-- Used for bounded indices (exposure, automation, augmentation, risk).

select {{ column_name }}
from {{ model }}
where {{ column_name }} is not null
  and ({{ column_name }} < {{ lower }} or {{ column_name }} > {{ upper }})

{% endtest %}
