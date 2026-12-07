# AI exposure ranking of technology roles

> Generated 2026-12-07 11:47 UTC from `data/warehouse/tech_jobs.duckdb`.
> Reproduce: `python scripts/analytics.py --finding role_ai_exposure`.

## Question

Which technology roles have the highest measured AI exposure?

## Metric definition

overall_exposure_index = 0.65 * Eloundou gamma + 0.35 * AIOE percentile, renormalised when a component is missing. Automation and augmentation are separate weighted indices on a 0-1 scale.

## Source datasets

Bronze: Eloundou GPT exposure, Felten AIOE, O*NET 29.3, BLS OEWS, BLS projections.

## Transformation models

stg_eloundou, stg_felten, int_onet_soc_features, int_occupation_exposure, int_role_soc_bridge, int_role_exposure, dim_role, mart_role_ai_exposure

## Filters

Technology roles only (role_taxonomy.is_tech).

## Observation period

O*NET 29.3, Eloundou 2023, Felten 2021, OEWS 2025, projections 2025-2035.

## Methodology

Employment-weighted average of SOC-level exposure within each role. Percentiles are relative ranks across the SOC universe.

## Distribution

| roles | median_exposure | min_exposure | max_exposure |
| --- | --- | --- | --- |
| 14 | 0.9173 | 0.7193 | 1 |

## Results

| role_name | overall_exposure_index | automation_index | augmentation_index | human_judgment_index | exposure_band | postings_last_12_months | median_salary_usd | pressure_tier |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Web and UX design | 1 | 0.6739 | 0.64 | 0.596 | Very high | 61 | 157,500 | High transformation |
| Data science ML and statistics | 0.9939 | 0.6705 | 0.7272 | 0.5969 | Very high | 45 | 214,500 | High transformation |
| QA and software testing | 0.9474 | 0.7385 | 0.5029 | 0.5353 | Very high | 49 | 51,527 | Displacement pressure |
| Other computer occupations | 0.9406 | 0.7227 | 0.6491 | 0.5997 | Very high | 889 | 135,200 | High transformation |
| Data and business analysis | 0.9336 | 0.6852 | 0.7215 | 0.6327 | Very high | 87 | 145,000 | High transformation |
| ML and AI engineering | 0.9238 | 0.6855 | 0.7037 | 0.591 | Very high | 401 | 155,500 | High transformation |
| Cybersecurity | 0.9179 | 0.6709 | 0.6818 | 0.5587 | Very high | 214 | 217,836 | High transformation |
| Data engineering and database architecture | 0.9168 | 0.713 | 0.5189 | 0.5877 | Very high | 142 | 116,250 | Displacement pressure |
| Software development and engineering | 0.9143 | 0.7039 | 0.4934 | 0.5647 | Very high | 1213 | 138,807 | Displacement pressure |
| Systems analysis | 0.9 | 0.685 | 0.7305 | 0.6538 | Very high | <NA> | nan | High transformation |
| IT management | 0.8819 | 0.6501 | 0.8098 | 0.652 | Very high | 183 | 173,100 | High transformation |
| Computer and information research | 0.8585 | 0.6508 | 0.6637 | 0.6233 | Very high | 7 | nan | High transformation |
| DevOps cloud and infrastructure | 0.8316 | 0.6902 | 0.624 | 0.6134 | Very high | 227 | 187,500 | High transformation |
| IT and network support | 0.7193 | 0.6697 | 0.5576 | 0.5782 | High | 37 | 130,549 | High transformation |

**Rows returned:** 14

## Limitations

Exposure is not displacement and the indices are not probabilities. AIOE uses 2010 SOC codes crosswalked to 2018 SOC. Some roles have no dedicated SOC.

## Reproduction command

```bash
python scripts/analytics.py --finding role_ai_exposure
```
