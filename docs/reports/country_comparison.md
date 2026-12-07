# Country comparison of technology labour markets

> Generated 2026-12-07 11:47 UTC from `data/warehouse/tech_jobs.duckdb`.
> Reproduce: `python scripts/analytics.py --finding country_comparison`.

## Question

How do the six target markets differ in demand, pay and AI exposure?

## Metric definition

Postings are distinct posting ids in the latest 12 months. Median salary is the USD midpoint of explicit salaries (>= 10 observations). Exposure is weighted by postings.

## Source datasets

Bronze: posting feeds (HN, Arbeitnow, Remotive, Remote OK, Jobicy, Himalayas), World Bank, ILOSTAT, BLS OEWS, INEGI ENOE.

## Transformation models

int_role_demand, int_country_demand, int_country_macro, fct_salary_observations, mart_country_comparison

## Filters

Six countries plus XX (unknown/global) in the mart; salary medians need >= 10 observations.

## Observation period

Postings latest 12 months; World Bank through 2025; ILOSTAT latest year per country.

## Methodology

Counts and medians from the same warehouse, converted to USD with the World Bank official exchange rate (PA.NUS.FCRF).

## Results

| country_code | country_name | postings_last_12_months | tech_postings_last_12_months | tech_posting_share | salary_observations | median_salary_usd | professional_employment_share | posting_weighted_ai_exposure |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| XX | Unknown or global | 3,264 | 1,897 | 0.5812 | 296 | 123,051 | nan | 0.9155 |
| US | United States | 1,374 | 1,049 | 0.7635 | 186 | 175,500 | 0.23 | 0.9163 |
| DE | Germany | 609 | 216 | 0.3547 | 21 | 84,749 | 0.236 | 0.9246 |
| GB | United Kingdom | 504 | 282 | 0.5595 | 25 | 105,336 | 0.251 | 0.9218 |
| CA | Canada | 105 | 79 | 0.7524 | 10 | 104,101 | nan | 0.911 |
| IN | India | 49 | 26 | 0.5306 | 2 | nan | 0.0585 | 0.9081 |
| MX | Mexico | 8 | 6 | 0.75 | <NA> | nan | 0.103 | 0.891 |

**Rows returned:** 7

## Limitations

Posting sources are not representative and are dominated by Hacker News. Country attribution uses text rules; 58% of postings are unknown/global. Nominal USD is not PPP-adjusted.

## Reproduction command

```bash
python scripts/analytics.py --finding country_comparison
```
