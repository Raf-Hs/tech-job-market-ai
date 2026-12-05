# ADR 0004: Composite exposure indices with explicit weights

## Status
Accepted (2026-12-04).

## Context
No single measure captures AI exposure. Eloundou et al. provide task-level GPT
exposure; Felten et al. provide an ability-based AIOE index; O*NET provides task
and context features. Combining them requires normative choices.

## Decision
Build three bounded indices from documented components:
- overall exposure: 0.65 Eloundou gamma + 0.35 AIOE percentile
- automation: 0.55 direct exposure percentile + 0.45 routine intensity
- augmentation: 0.55 complementary exposure percentile + 0.45 cognitive profile

All weights are dbt variables. Missing components are renormalised, not imputed.
The indices are labelled analytical constructs, never official measurements.

## Consequences
- Rankings can be sensitivity-tested by changing one YAML value.
- The weights are defensible but not uniquely correct.
- Exposure is explicitly not displacement; a separate heuristic risk score is
  labelled as such.
- SOC revision differences (2010 vs 2018) require a documented crosswalk.
