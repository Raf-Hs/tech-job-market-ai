# United States versus Mexico by role

> Generated 2026-12-07 11:47 UTC from `data/warehouse/tech_jobs.duckdb`.
> Reproduce: `python scripts/analytics.py --finding mexico_vs_us`.

## Question

How does technology employment and pay compare between the US and Mexico?

## Metric definition

US employment is OEWS 2025 summed over primary-owned SOCs. Mexico employment is ENOE 2026 Q2 mapped through SINCO. Wage ratio = US median annual wage / Mexico annualised median income converted at the official rate.

## Source datasets

Bronze: BLS OEWS, INEGI ENOE 2026 Q2, World Bank exchange rates.

## Transformation models

int_role_official, int_mexico_role, int_fx_rates, dim_role, mart_mexico_vs_us

## Filters

Roles with data in either country; ENOE mapped SINCO codes only.

## Observation period

US 2025; Mexico 2026 Q2.

## Methodology

Nominal medians. Mexico monthly income is annualised (x12) and converted to USD at the 2025 official average exchange rate.

## Results

| role_name | us_employment | mx_employment | mx_to_us_employment_ratio | us_median_wage_usd | mx_median_income_mxn | mx_median_income_usd | us_to_mx_wage_ratio |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Software development and engineering | 1,850,310 | 370,581 | 0.2003 | 132,562 | 36,000 | 22,456 | 5.9 |
| IT and network support | 863,380 | 151,247 | 0.1752 | 64,291 | 32,000 | 19,961 | 3.22 |
| IT management | 670,570 | 25,418 | 0.0379 | 175,140 | 77,419 | 48,293 | 3.63 |
| Systems analysis | 519,530 | nan | nan | 105,850 | nan | nan | nan |
| DevOps cloud and infrastructure | 494,080 | 11,168 | 0.0226 | 111,833 | 30,000 | 18,713 | 5.98 |
| Other computer occupations | 435,370 | nan | nan | 116,580 | nan | nan | nan |
| Data science ML and statistics | 403,700 | nan | nan | 110,414 | nan | nan | nan |
| Cybersecurity | 190,650 | nan | nan | 129,180 | nan | nan | nan |
| QA and software testing | 186,740 | nan | nan | 104,300 | nan | nan | nan |
| Data engineering and database architecture | 137,130 | nan | nan | 121,698 | nan | nan | nan |
| Web and UX design | 113,330 | nan | nan | 104,000 | nan | nan | nan |
| Computer and information research | 37,200 | nan | nan | 140,300 | nan | nan | nan |

**Rows returned:** 12

## Limitations

SINCO groups software developers and analysts together. Self-reported income. No PPP adjustment in the headline ratio. The mapping is coarse and documented.

## Reproduction command

```bash
python scripts/analytics.py --finding mexico_vs_us
```
