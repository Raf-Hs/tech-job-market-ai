# ADR 0003: Role taxonomy with single-owner SOC mapping

## Status
Accepted (2026-12-04).

## Context
Official classifications (SOC, SINCO, ISCO) do not isolate modern roles such as
data engineer, ML engineer or data analyst. Mapping one SOC to several roles is
useful for description but double counts employment if used for totals.

## Decision
Keep a 16-role analytical taxonomy with two mappings:
- `occupation_soc.csv`: many-to-many, used for descriptive joins.
- `soc_role_primary.csv`: exactly one owner per SOC, used for official
  employment, wages and projections.

Roles without a dedicated SOC report `NULL` official employment rather than a
proxy number, and their demand is measured from postings.

## Consequences
- Role employment totals add up without double counting.
- Derived roles have no official employment, which is honest but limits
  comparison.
- The taxonomy is a judgement call; it is versioned as a seed and reviewable.
