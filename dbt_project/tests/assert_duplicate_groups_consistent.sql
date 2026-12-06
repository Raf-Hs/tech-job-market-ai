-- Fails if a duplicate group is internally inconsistent: fewer than two
-- postings, more sources than postings, or a cross-source flag without two
-- distinct sources.
select
    canonical_key,
    n_postings,
    n_sources,
    is_cross_source
from {{ ref('mart_posting_duplicates') }}
where n_postings < 2
   or n_sources < 1
   or n_sources > n_postings
   or (is_cross_source and n_sources < 2)
