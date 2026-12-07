# Automation versus augmentation across technology roles

> Generated 2026-12-07 11:47 UTC from `data/warehouse/tech_jobs.duckdb`.
> Reproduce: `python scripts/analytics.py --finding automation_vs_augmentation`.

## Question

Which roles lean toward task automation and which toward augmentation?

## Metric definition

automation = 0.55 * percentile(E1) + 0.45 * routine_intensity; augmentation = 0.55 * percentile(E2) + 0.45 * cognitive_profile; correlation is Pearson across technology roles.

## Source datasets

Bronze: Eloundou GPT exposure, O*NET 29.3.

## Transformation models

int_occupation_exposure, int_role_exposure, mart_role_ai_exposure

## Filters

Technology roles only.

## Observation period

Static research measures (2021, 2023) with O*NET 29.3 task ratings.

## Methodology

The two indices are compared with a Pearson correlation. A strongly negative correlation would mean they are opposites; a weak one means they are distinct dimensions.

## Correlation

| automation_augmentation_corr | roles |
| --- | --- |
| -0.6439 | 14 |

## Results

| role_name | automation_index | augmentation_index | net_automation_pressure | augmentation_advantage | pressure_tier |
| --- | --- | --- | --- | --- | --- |
| QA and software testing | 0.7385 | 0.5029 | 0.2356 | -0.2356 | Displacement pressure |
| Other computer occupations | 0.7227 | 0.6491 | 0.0736 | -0.0736 | High transformation |
| Data engineering and database architecture | 0.713 | 0.5189 | 0.1941 | -0.1941 | Displacement pressure |
| Software development and engineering | 0.7039 | 0.4934 | 0.2105 | -0.2105 | Displacement pressure |
| DevOps cloud and infrastructure | 0.6902 | 0.624 | 0.0662 | -0.0662 | High transformation |
| ML and AI engineering | 0.6855 | 0.7037 | -0.0182 | 0.0182 | High transformation |
| Data and business analysis | 0.6852 | 0.7215 | -0.0363 | 0.0363 | High transformation |
| Systems analysis | 0.685 | 0.7305 | -0.0455 | 0.0455 | High transformation |
| Web and UX design | 0.6739 | 0.64 | 0.0339 | -0.0339 | High transformation |
| Cybersecurity | 0.6709 | 0.6818 | -0.0109 | 0.0109 | High transformation |
| Data science ML and statistics | 0.6705 | 0.7272 | -0.0567 | 0.0567 | High transformation |
| IT and network support | 0.6697 | 0.5576 | 0.1121 | -0.1121 | High transformation |
| Computer and information research | 0.6508 | 0.6637 | -0.0129 | 0.0129 | High transformation |
| IT management | 0.6501 | 0.8098 | -0.1597 | 0.1597 | High transformation |

**Rows returned:** 14

## Limitations

The weights are normative. O*NET ratings are survey-based and US-centric. Correlation across 14 roles is descriptive.

## Reproduction command

```bash
python scripts/analytics.py --finding automation_vs_augmentation
```
