-- Fails if any bounded index falls outside [0, 1].
select
    soc_code,
    overall_exposure_index,
    automation_index,
    augmentation_index
from {{ ref('int_occupation_exposure') }}
where overall_exposure_index < 0 or overall_exposure_index > 1
   or automation_index < 0 or automation_index > 1
   or augmentation_index < 0 or augmentation_index > 1
