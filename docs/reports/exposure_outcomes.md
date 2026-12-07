# Exposure versus projected growth and wages

> Generated 2026-12-07 11:47 UTC from `data/warehouse/tech_jobs.duckdb`.
> Reproduce: `python scripts/analytics.py --finding exposure_outcomes`.

## Question

Do occupations with higher AI exposure differ in projected growth or pay?

## Metric definition

Pearson/Spearman correlations with 95% bootstrap intervals; OLS with HC1 robust standard errors controlling for log wage and O*NET job zone.

## Source datasets

Bronze: O*NET 29.3, Eloundou, Felten, BLS OEWS, BLS projections.

## Transformation models

int_occupation_exposure, dim_occupation, mart_exposure_outcomes, mart_exposure_outcomes_ols

## Filters

Detailed SOCs with non-null exposure and outcome (n ~ 775).

## Observation period

Cross-section: OEWS 2025 and projections 2025-2035.

## Methodology

Bootstrap resamples observation pairs 2,000 times with a fixed seed. OLS standard errors are HC1. Intervals use the normal approximation.

## Results

| kind | metric | n | estimate | ci_low | ci_high |
| --- | --- | --- | --- | --- | --- |
| correlation | augmentation_vs_log_wage_pearson | 739 | 0.6077 | 0.5634 | 0.6493 |
| correlation | augmentation_vs_log_wage_spearman | 739 | 0.646 | 0.6043 | 0.6867 |
| correlation | augmentation_vs_projected_growth_pearson | 742 | 0.2709 | 0.2157 | 0.3303 |
| correlation | augmentation_vs_projected_growth_spearman | 742 | 0.2748 | 0.2094 | 0.3398 |
| correlation | automation_vs_log_wage_pearson | 739 | 0.3413 | 0.2753 | 0.407 |
| correlation | automation_vs_log_wage_spearman | 739 | 0.4073 | 0.3435 | 0.4679 |
| correlation | automation_vs_projected_growth_pearson | 742 | -0.0166 | -0.0986 | 0.0679 |
| correlation | automation_vs_projected_growth_spearman | 742 | 0.017 | -0.061 | 0.0936 |
| correlation | exposure_vs_log_wage_pearson | 772 | 0.5133 | 0.4672 | 0.5621 |
| correlation | exposure_vs_log_wage_spearman | 772 | 0.5507 | 0.5054 | 0.5959 |
| correlation | exposure_vs_openings_intensity_pearson | 775 | -0.0304 | -0.1972 | 0.0008 |
| correlation | exposure_vs_openings_intensity_spearman | 775 | -0.2814 | -0.3408 | -0.2195 |
| correlation | exposure_vs_projected_growth_pearson | 775 | 0.146 | 0.0726 | 0.2203 |
| correlation | exposure_vs_projected_growth_spearman | 775 | 0.1519 | 0.0809 | 0.2231 |
| ols | growth_auto_aug: augmentation_index | 739 | 16.1993 | 11.446 | 20.9526 |
| ols | growth_auto_aug: automation_index | 739 | -18.4105 | -24.3326 | -12.4884 |
| ols | growth_auto_aug: intercept | 739 | -34.0807 | -47.7506 | -20.4107 |
| ols | growth_auto_aug: log_wage | 739 | 3.2415 | 1.9435 | 4.5395 |
| ols | growth_controls: intercept | 739 | -28.2258 | -42.1197 | -14.3319 |
| ols | growth_controls: job_zone | 739 | 2.5755 | 1.9154 | 3.2357 |
| ols | growth_controls: log_wage | 739 | 2.227 | 0.8989 | 3.5552 |
| ols | growth_controls: overall_exposure_index | 739 | -4.9516 | -7.3867 | -2.5164 |
| ols | wage_controls: intercept | 739 | 10.2586 | 10.1945 | 10.3228 |
| ols | wage_controls: job_zone | 739 | 0.26 | 0.2268 | 0.2933 |
| ols | wage_controls: overall_exposure_index | 739 | 0.0561 | -0.046 | 0.1582 |

**Rows returned:** 25

## Limitations

Observational; cannot identify causal effects. Exposure shares O*NET sources with job zone. Projections are scenarios, not outcomes.

## Reproduction command

```bash
python scripts/analytics.py --finding exposure_outcomes
```
