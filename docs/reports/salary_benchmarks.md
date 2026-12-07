# Explicit salary distribution by role

> Generated 2026-12-07 11:47 UTC from `data/warehouse/tech_jobs.duckdb`.
> Reproduce: `python scripts/analytics.py --finding salary_benchmarks`.

## Question

What do postings that disclose pay offer by role?

## Metric definition

Median, p25 and p75 of the annual USD salary midpoint for plausible observations (5,000-1,500,000 USD), all years.

## Source datasets

Bronze: posting feeds with explicit salary fields.

## Transformation models

stg_postings, int_fx_rates, fct_salary_observations

## Filters

Technology postings with both salary bounds and a posting date; is_plausible.

## Observation period

2019-2026 postings.

## Methodology

Direct percentiles of the converted midpoint. No adjustment for seniority, country or role.

## Results

| role_key | observations | median_salary_usd | p25_salary_usd | p75_salary_usd |
| --- | --- | --- | --- | --- |
| other_computer | 586 | 132,915 | 62,242 | 208,000 |
| cybersecurity | 199 | 131,670 | 47,840 | 240,545 |
| it_management | 160 | 129,270 | 46,118 | 208,000 |
| ml_ai_engineering | 364 | 128,960 | 41,600 | 350,500 |
| it_support | 23 | 125,500 | 94,300 | 170,399 |
| data_science | 50 | 125,000 | 32,760 | 176,277 |
| software_development | 1681 | 125,000 | 78,000 | 175,000 |
| data_engineering | 174 | 125,000 | 84,367 | 208,000 |
| systems_analysis | 1 | 114,400 | 114,400 | 114,400 |
| devops_cloud | 265 | 110,000 | 74,880 | 187,500 |
| web_design | 73 | 104,000 | 58,759 | 208,000 |
| qa_testing | 24 | 79,675 | 51,162 | 98,271 |
| data_analysis | 100 | 61,200 | 41,600 | 175,450 |

**Rows returned:** 13

## Limitations

Only about 10% of postings disclose pay and disclosure is selective. Samples overlap and are not representative.

## Reproduction command

```bash
python scripts/analytics.py --finding salary_benchmarks
```
