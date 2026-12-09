# Data Dictionary

> Generated from the live DuckDB Gold schema by `scripts/generate_docs.py`. Do not edit by hand.

Warehouse: `data/warehouse/tech_jobs.duckdb` (built 2026-12-09).

Schemas:

- `main_seeds` -- dbt seeds (taxonomies and reference data).
- `main_silver` -- staging views and intermediate tables.
- `main_gold` -- dimensions, facts and analytics marts documented below.

## Gold tables

### `dim_country`

**Purpose:** Country dimension  
**Grain:** One row per country code, including XX (unknown/global).  
**Rows in this build:** 7

US and MX are the primary markets. Macro columns are the latest World Bank year.

| column | type |
| --- | --- |
| `country_code` | `VARCHAR` |
| `iso3` | `VARCHAR` |
| `country_name` | `VARCHAR` |
| `region` | `VARCHAR` |
| `currency` | `VARCHAR` |
| `income_group` | `VARCHAR` |
| `is_primary_market` | `BOOLEAN` |
| `notes` | `VARCHAR` |
| `latest_macro_year` | `INTEGER` |
| `exchange_rate_lcu_per_usd` | `DOUBLE` |
| `gdp_per_capita_usd` | `DOUBLE` |
| `unemployment_pct` | `DOUBLE` |
| `labor_force_participation_pct` | `DOUBLE` |
| `internet_users_pct` | `DOUBLE` |
| `rd_expenditure_pct_gdp` | `DOUBLE` |
| `population` | `DOUBLE` |

### `dim_data_source`

**Purpose:** Data source dimension  
**Grain:** One row per catalogued source.  
**Rows in this build:** 24

Generated from config/sources.yaml.

| column | type |
| --- | --- |
| `source_key` | `VARCHAR` |
| `id` | `VARCHAR` |
| `name` | `VARCHAR` |
| `owner` | `VARCHAR` |
| `url` | `VARCHAR` |
| `source_type` | `VARCHAR` |
| `frequency` | `VARCHAR` |
| `availability` | `VARCHAR` |
| `license` | `VARCHAR` |
| `limitations` | `VARCHAR` |
| `used_for` | `VARCHAR` |
| `status` | `VARCHAR` |

### `dim_date`

**Purpose:** Date dimension  
**Grain:** One row per calendar day, 2019-2026.  
**Rows in this build:** 2,922

Generated.

| column | type |
| --- | --- |
| `date_key` | `DATE` |
| `date_day` | `DATE` |
| `year` | `INTEGER` |
| `quarter` | `INTEGER` |
| `month` | `INTEGER` |
| `month_name` | `VARCHAR` |
| `year_month` | `VARCHAR` |
| `day_of_month` | `INTEGER` |
| `day_of_week` | `INTEGER` |
| `is_weekend` | `BOOLEAN` |

### `dim_industry`

**Purpose:** Industry dimension  
**Grain:** One row per industry key.  
**Rows in this build:** 251

CES industry codes and Felten AIOE NAICS codes are prefixed to stay unique.

| column | type |
| --- | --- |
| `industry_key` | `VARCHAR` |
| `industry_code` | `VARCHAR` |
| `industry_name` | `VARCHAR` |
| `industry_source` | `VARCHAR` |
| `ai_exposure_index` | `DOUBLE` |
| `ces_employment_thousands` | `DOUBLE` |

### `dim_occupation`

**Purpose:** Occupation dimension  
**Grain:** One row per OEWS SOC (6-digit).  
**Rows in this build:** 1,104

Combines OEWS employment and wages, BLS projections, O*NET features and AI exposure. Role mapping comes from occupation_soc.

| column | type |
| --- | --- |
| `occupation_key` | `VARCHAR` |
| `soc_code` | `VARCHAR` |
| `soc_code_dashed` | `VARCHAR` |
| `occupation_title` | `VARCHAR` |
| `occupation_level` | `VARCHAR` |
| `is_tech_soc` | `BOOLEAN` |
| `role_id` | `VARCHAR` |
| `oews_employment_2025` | `DOUBLE` |
| `employment_rse` | `DOUBLE` |
| `oews_annual_mean_wage` | `DOUBLE` |
| `oews_annual_median_wage` | `DOUBLE` |
| `annual_p10_wage` | `DOUBLE` |
| `annual_p90_wage` | `DOUBLE` |
| `location_quotient` | `DOUBLE` |
| `projected_employment_2025` | `DOUBLE` |
| `projected_employment_2035` | `DOUBLE` |
| `projected_employment_change` | `DOUBLE` |
| `projected_change_pct` | `DOUBLE` |
| `projected_annual_openings` | `DOUBLE` |
| `projected_median_annual_wage` | `DOUBLE` |
| `cognitive_profile` | `DOUBLE` |
| `routine_intensity` | `DOUBLE` |
| `human_judgment_profile` | `DOUBLE` |
| `social_interaction` | `DOUBLE` |
| `physical_intensity` | `DOUBLE` |
| `job_zone` | `INTEGER` |
| `task_count` | `BIGINT` |
| `emerging_task_count` | `HUGEINT` |
| `ai_or_sme_task_count` | `HUGEINT` |
| `technology_skill_count` | `BIGINT` |
| `hot_technology_count` | `HUGEINT` |
| `overall_exposure_index` | `DOUBLE` |
| `automation_index` | `DOUBLE` |
| `augmentation_index` | `DOUBLE` |
| `exposure_band` | `VARCHAR` |
| `aioe_percentile` | `DOUBLE` |
| `eloundou_gamma` | `DOUBLE` |
| `analytical_ability` | `DOUBLE` |
| `communication_ability` | `DOUBLE` |
| `technical_knowledge` | `DOUBLE` |
| `investigative_interest` | `DOUBLE` |
| `social_interest` | `DOUBLE` |
| `conventional_interest` | `DOUBLE` |

### `dim_role`

**Purpose:** Analytical role dimension  
**Grain:** One row per role in the 16-role taxonomy.  
**Rows in this build:** 16

Official employment exists only for roles with a dedicated primary SOC. Derived roles are measured from postings.

| column | type |
| --- | --- |
| `role_key` | `VARCHAR` |
| `role_id` | `VARCHAR` |
| `role_name` | `VARCHAR` |
| `role_family` | `VARCHAR` |
| `primary_soc_code` | `VARCHAR` |
| `proxy_soc_codes` | `VARCHAR` |
| `is_derived` | `BOOLEAN` |
| `is_tech` | `BOOLEAN` |
| `description` | `VARCHAR` |
| `measurement_note` | `VARCHAR` |
| `primary_soc_count` | `BIGINT` |
| `official_employment_2025` | `DOUBLE` |
| `official_median_wage_usd` | `DOUBLE` |
| `official_mean_wage_usd` | `DOUBLE` |
| `official_location_quotient` | `DOUBLE` |
| `projected_employment_2025` | `DOUBLE` |
| `projected_employment_2035` | `DOUBLE` |
| `projected_change_pct` | `DOUBLE` |
| `projected_annual_openings` | `DOUBLE` |
| `official_measurement` | `VARCHAR` |
| `soc_count` | `BIGINT` |
| `overall_exposure_index` | `DOUBLE` |
| `automation_index` | `DOUBLE` |
| `augmentation_index` | `DOUBLE` |
| `human_judgment_index` | `DOUBLE` |
| `exposure_coverage` | `DOUBLE` |
| `postings_last_12_months` | `BIGINT` |
| `latest_posting_month` | `TIMESTAMP` |
| `posting_countries` | `BIGINT` |

### `dim_skill`

**Purpose:** Skill dimension  
**Grain:** One row per curated skill.  
**Rows in this build:** 67

Taxonomy is defined in seeds/skills.csv.

| column | type |
| --- | --- |
| `skill_key` | `VARCHAR` |
| `skill_id` | `VARCHAR` |
| `skill_name` | `VARCHAR` |
| `category` | `VARCHAR` |
| `analysis_group` | `VARCHAR` |
| `is_ai_related` | `BOOLEAN` |
| `is_legacy` | `BOOLEAN` |
| `aliases_regex` | `VARCHAR` |
| `postings_all_time` | `HUGEINT` |
| `postings_last_12_months` | `HUGEINT` |
| `latest_posting_month` | `TIMESTAMP` |

### `fct_country_context`

**Purpose:** Country context fact  
**Grain:** One row per country (ISO3) and year.  
**Rows in this build:** 96

World Bank indicators, including the official exchange rate used for currency conversion.

| column | type |
| --- | --- |
| `country_key` | `VARCHAR` |
| `country_iso3` | `VARCHAR` |
| `year` | `INTEGER` |
| `exchange_rate_lcu_per_usd` | `DOUBLE` |
| `ppp_conversion_factor` | `DOUBLE` |
| `gdp_ppp_current_intl` | `DOUBLE` |
| `gdp_per_capita_usd` | `DOUBLE` |
| `labor_force_participation_pct` | `DOUBLE` |
| `unemployment_pct` | `DOUBLE` |
| `internet_users_pct` | `DOUBLE` |
| `gross_capital_formation_pct_gdp` | `DOUBLE` |
| `tertiary_enrollment_pct` | `DOUBLE` |
| `industry_value_added_pct_gdp` | `DOUBLE` |
| `rd_expenditure_pct_gdp` | `DOUBLE` |
| `population` | `DOUBLE` |

### `fct_country_occupation`

**Purpose:** Country occupation fact  
**Grain:** One row per country, year and ISCO-08 group.  
**Rows in this build:** 727

ILOSTAT; one-digit ISCO groups only, so it is context, not role detail.

| column | type |
| --- | --- |
| `country_key` | `VARCHAR` |
| `country_iso3` | `VARCHAR` |
| `country_name` | `VARCHAR` |
| `year` | `INTEGER` |
| `occupation_group` | `VARCHAR` |
| `occupation_group_label` | `VARCHAR` |
| `is_total` | `BOOLEAN` |
| `employment_thousands` | `DOUBLE` |
| `employment_share` | `DOUBLE` |

### `fct_industry_ai_exposure`

**Purpose:** Industry AI exposure fact  
**Grain:** One row per NAICS code.  
**Rows in this build:** 246

Felten AIOE industry exposure and its percentile.

| column | type |
| --- | --- |
| `industry_key` | `VARCHAR` |
| `naics_code` | `VARCHAR` |
| `industry_name` | `VARCHAR` |
| `ai_exposure_index` | `DOUBLE` |
| `ai_exposure_percentile` | `DOUBLE` |

### `fct_job_postings`

**Purpose:** Posting fact  
**Grain:** One row per distinct posting.  
**Rows in this build:** 51,305

Atomic posting grain behind the role and skill demand facts. source_key maps to dim_data_source; salary fields are annualised but not yet converted.

| column | type |
| --- | --- |
| `posting_key` | `VARCHAR` |
| `posting_id` | `VARCHAR` |
| `date_key` | `DATE` |
| `country_key` | `VARCHAR` |
| `role_key` | `VARCHAR` |
| `source_key` | `VARCHAR` |
| `source` | `VARCHAR` |
| `posted_month` | `TIMESTAMP` |
| `is_tech` | `BOOLEAN` |
| `is_remote` | `BOOLEAN` |
| `title` | `VARCHAR` |
| `company` | `VARCHAR` |
| `description_chars` | `BIGINT` |
| `salary_raw` | `VARCHAR` |
| `salary_currency` | `VARCHAR` |
| `salary_period` | `VARCHAR` |
| `salary_period_assumed` | `BOOLEAN` |
| `salary_confidence` | `VARCHAR` |
| `annual_salary_min` | `DOUBLE` |
| `annual_salary_max` | `DOUBLE` |

### `fct_labor_market_monthly`

**Purpose:** Labour market fact  
**Grain:** One row per BLS series and month.  
**Rows in this build:** 1,567

CES employment and JOLTS openings, hires, quits and layoffs for the Information sector and comparison series.

| column | type |
| --- | --- |
| `date_key` | `DATE` |
| `series_key` | `VARCHAR` |
| `source_dataset` | `VARCHAR` |
| `measure` | `VARCHAR` |
| `industry_key` | `VARCHAR` |
| `industry_code` | `VARCHAR` |
| `industry_name` | `VARCHAR` |
| `seasonal_adjustment` | `VARCHAR` |
| `year` | `INTEGER` |
| `period` | `VARCHAR` |
| `period_month` | `INTEGER` |
| `period_date` | `DATE` |
| `value` | `DOUBLE` |
| `unit` | `VARCHAR` |
| `footnotes` | `VARCHAR` |

### `fct_mexico_employment`

**Purpose:** Mexico employment fact  
**Grain:** One row per role and ENOE period.  
**Rows in this build:** 5

ENOE 2026 Q2, mapped through the SINCO crosswalk. Income is monthly MXN.

| column | type |
| --- | --- |
| `country_key` | `VARCHAR` |
| `role_key` | `VARCHAR` |
| `period` | `VARCHAR` |
| `is_tech` | `BOOLEAN` |
| `sinco_code_count` | `BIGINT` |
| `employed` | `DOUBLE` |
| `weighted_median_income_mxn` | `DOUBLE` |
| `weighted_mean_income_mxn` | `DOUBLE` |
| `min_sinco_median_income_mxn` | `DOUBLE` |
| `max_sinco_median_income_mxn` | `DOUBLE` |
| `sample_persons` | `HUGEINT` |

### `fct_occupation_employment`

**Purpose:** Occupation employment fact  
**Grain:** One row per SOC.  
**Rows in this build:** 1,104

Official OEWS 2025 and BLS 2025-2035 projections.

| column | type |
| --- | --- |
| `occupation_key` | `VARCHAR` |
| `soc_code` | `VARCHAR` |
| `role_id` | `VARCHAR` |
| `occupation_title` | `VARCHAR` |
| `is_tech_soc` | `BOOLEAN` |
| `oews_employment_2025` | `DOUBLE` |
| `oews_annual_median_wage` | `DOUBLE` |
| `oews_annual_mean_wage` | `DOUBLE` |
| `annual_p10_wage` | `DOUBLE` |
| `annual_p90_wage` | `DOUBLE` |
| `location_quotient` | `DOUBLE` |
| `projected_employment_2025` | `DOUBLE` |
| `projected_employment_2035` | `DOUBLE` |
| `projected_employment_change` | `DOUBLE` |
| `projected_change_pct` | `DOUBLE` |
| `projected_annual_openings` | `DOUBLE` |
| `projected_median_annual_wage` | `DOUBLE` |

### `fct_role_demand`

**Purpose:** Role demand fact  
**Grain:** One row per date, country and role.  
**Rows in this build:** 4,097

Distinct postings, companies, remote share and salary observations.

| column | type |
| --- | --- |
| `date_key` | `DATE` |
| `country_key` | `VARCHAR` |
| `role_key` | `VARCHAR` |
| `posted_month` | `TIMESTAMP` |
| `postings` | `BIGINT` |
| `companies` | `BIGINT` |
| `remote_share` | `DOUBLE` |
| `salary_observations` | `BIGINT` |
| `median_salary_min` | `DOUBLE` |
| `median_salary_max` | `DOUBLE` |
| `source_count` | `BIGINT` |
| `sources` | `VARCHAR` |

### `fct_salary_observations`

**Purpose:** Salary fact  
**Grain:** One row per posting with an explicit salary.  
**Rows in this build:** 4,099

annual_salary_*_usd are converted with World Bank PA.NUS.FCRF. is_plausible flags midpoints between 5,000 and 1,500,000 USD.

| column | type |
| --- | --- |
| `salary_observation_key` | `VARCHAR` |
| `date_key` | `DATE` |
| `country_key` | `VARCHAR` |
| `role_key` | `VARCHAR` |
| `source` | `VARCHAR` |
| `posted_date` | `DATE` |
| `posted_month` | `TIMESTAMP` |
| `company` | `VARCHAR` |
| `annual_salary_min` | `DOUBLE` |
| `annual_salary_max` | `DOUBLE` |
| `annual_salary_midpoint` | `DOUBLE` |
| `salary_currency` | `VARCHAR` |
| `salary_period` | `VARCHAR` |
| `salary_confidence` | `VARCHAR` |
| `lcu_per_usd` | `DOUBLE` |
| `annual_salary_min_usd` | `DOUBLE` |
| `annual_salary_max_usd` | `DOUBLE` |
| `annual_salary_midpoint_usd` | `DOUBLE` |
| `is_plausible` | `BOOLEAN` |

### `fct_skill_demand`

**Purpose:** Skill demand fact  
**Grain:** One row per date, country, role and skill.  
**Rows in this build:** 50,992

postings_with_skill is a distinct posting count; posting_penetration divides by total postings for the same grain.

| column | type |
| --- | --- |
| `date_key` | `DATE` |
| `country_key` | `VARCHAR` |
| `role_key` | `VARCHAR` |
| `skill_key` | `VARCHAR` |
| `posted_month` | `TIMESTAMP` |
| `postings_with_skill` | `BIGINT` |
| `total_postings` | `BIGINT` |
| `posting_penetration` | `DOUBLE` |
| `is_ai_related` | `BOOLEAN` |

### `mart_ai_skill_adoption`

**Purpose:** AI skill adoption mart  
**Grain:** One row per country and year.  
**Rows in this build:** 55

Distinct tech postings and distinct postings mentioning an AI skill. is_partial_year marks the incomplete current year.

| column | type |
| --- | --- |
| `country_key` | `VARCHAR` |
| `year` | `INTEGER` |
| `ai_skill_postings` | `BIGINT` |
| `tech_postings` | `BIGINT` |
| `ai_skill_posting_share` | `DOUBLE` |
| `is_partial_year` | `BOOLEAN` |

### `mart_country_comparison`

**Purpose:** Country comparison mart  
**Grain:** One row per country.  
**Rows in this build:** 7

Postings, salaries, macro context, occupational structure and posting-weighted AI exposure.

| column | type |
| --- | --- |
| `country_code` | `VARCHAR` |
| `country_name` | `VARCHAR` |
| `region` | `VARCHAR` |
| `income_group` | `VARCHAR` |
| `currency` | `VARCHAR` |
| `is_primary_market` | `BOOLEAN` |
| `macro_year` | `INTEGER` |
| `gdp_per_capita_usd` | `DOUBLE` |
| `unemployment_pct` | `DOUBLE` |
| `labor_force_participation_pct` | `DOUBLE` |
| `internet_users_pct` | `DOUBLE` |
| `rd_expenditure_pct_gdp` | `DOUBLE` |
| `population` | `DOUBLE` |
| `ilostat_year` | `INTEGER` |
| `professional_employment_share` | `DOUBLE` |
| `postings_last_12_months` | `HUGEINT` |
| `tech_postings_last_12_months` | `HUGEINT` |
| `tech_posting_share` | `DOUBLE` |
| `remote_posting_share` | `DOUBLE` |
| `salary_observations` | `BIGINT` |
| `median_salary_usd` | `DOUBLE` |
| `top_role_id` | `VARCHAR` |
| `top_skill_id` | `VARCHAR` |
| `posting_weighted_ai_exposure` | `DOUBLE` |
| `posting_weighted_automation` | `DOUBLE` |
| `posting_weighted_augmentation` | `DOUBLE` |
| `mx_tech_employment` | `DOUBLE` |
| `mx_tech_median_income_mxn` | `DOUBLE` |
| `mx_tech_median_income_usd` | `DOUBLE` |

### `mart_country_indicator_context`

**Purpose:** Country indicator context  
**Grain:** One row per country, indicator and latest year.  
**Rows in this build:** 120

World Bank values with rank across the six countries and ratio to the US. country_key is ISO2; country_iso3 preserves the source code.

| column | type |
| --- | --- |
| `country_key` | `VARCHAR` |
| `country_iso3` | `VARCHAR` |
| `country_name` | `VARCHAR` |
| `indicator_code` | `VARCHAR` |
| `indicator_name` | `VARCHAR` |
| `year` | `INTEGER` |
| `value` | `DOUBLE` |
| `rank_desc` | `BIGINT` |
| `ratio_to_us` | `DOUBLE` |
| `is_readiness_component` | `BOOLEAN` |

### `mart_country_skill_specialization`

**Purpose:** Country skill specialisation mart  
**Grain:** One row per country and skill (>= 10 postings).  
**Rows in this build:** 141

Location quotient of skill share versus the global share in the latest 12 months of postings.

| column | type |
| --- | --- |
| `country_key` | `VARCHAR` |
| `skill_key` | `VARCHAR` |
| `postings_with_skill` | `HUGEINT` |
| `country_share` | `DOUBLE` |
| `global_share` | `DOUBLE` |
| `specialization_lq` | `DOUBLE` |
| `country_skill_rank` | `BIGINT` |

### `mart_country_source_coverage`

**Purpose:** Country-source posting coverage  
**Grain:** One row per country and source.  
**Rows in this build:** 30

share_of_source is the country mix of a source; share_of_country is the source mix of a country.

| column | type |
| --- | --- |
| `country_key` | `VARCHAR` |
| `country_name` | `VARCHAR` |
| `source_key` | `VARCHAR` |
| `postings` | `BIGINT` |
| `tech_postings` | `HUGEINT` |
| `share_of_source` | `DOUBLE` |
| `share_of_country` | `DOUBLE` |

### `mart_country_tech_readiness`

**Purpose:** Technology readiness comparison  
**Grain:** One row per country.  
**Rows in this build:** 6

Equal-weight percentile composite of R&D, researchers, tertiary enrolment, internet, broadband and high-tech exports (>= 4 components). A descriptive ranking of six countries, not an official index.

| column | type |
| --- | --- |
| `country_key` | `VARCHAR` |
| `country_name` | `VARCHAR` |
| `rd_expenditure_pct_gdp` | `DOUBLE` |
| `researchers_per_million` | `DOUBLE` |
| `tertiary_enrollment_pct` | `DOUBLE` |
| `internet_users_pct` | `DOUBLE` |
| `broadband_per_100` | `DOUBLE` |
| `high_tech_exports_pct` | `DOUBLE` |
| `component_count` | `INTEGER` |
| `tech_readiness_score` | `DOUBLE` |
| `tech_readiness_rank` | `BIGINT` |

### `mart_data_quality`

**Purpose:** Data quality mart  
**Grain:** One row per dataset and check.  
**Rows in this build:** 29

Row counts, duplicate keys, null keys, freshness and coverage. status is pass, warn, fail or info.

| column | type |
| --- | --- |
| `check_id` | `BIGINT` |
| `dataset` | `VARCHAR` |
| `check_name` | `VARCHAR` |
| `rows_checked` | `HUGEINT` |
| `issues` | `HUGEINT` |
| `issue_rate` | `DOUBLE` |
| `status` | `VARCHAR` |
| `details` | `VARCHAR` |
| `checked_at` | `TIMESTAMP WITH TIME ZONE` |

### `mart_displacement_risk`

**Purpose:** Displacement risk mart  
**Grain:** One row per technology role.  
**Rows in this build:** 14

Composite risk score (45% automation, 30% exposure, 25% inverse augmentation), risk quartile and observed posting change. This is an analytical heuristic, not a probability of job loss.

| column | type |
| --- | --- |
| `role_id` | `VARCHAR` |
| `role_name` | `VARCHAR` |
| `role_family` | `VARCHAR` |
| `is_derived` | `BOOLEAN` |
| `official_measurement` | `VARCHAR` |
| `official_employment_2025` | `DOUBLE` |
| `official_median_wage_usd` | `DOUBLE` |
| `projected_change_pct` | `DOUBLE` |
| `overall_exposure_index` | `DOUBLE` |
| `automation_index` | `DOUBLE` |
| `augmentation_index` | `DOUBLE` |
| `human_judgment_index` | `DOUBLE` |
| `postings_last_12m` | `HUGEINT` |
| `postings_prior_12m` | `HUGEINT` |
| `observed_posting_change` | `DOUBLE` |
| `displacement_risk_score` | `DOUBLE` |
| `risk_quartile` | `BIGINT` |
| `risk_tier` | `VARCHAR` |
| `exposure_balance` | `VARCHAR` |

### `mart_executive_kpis`

**Purpose:** Executive KPI mart  
**Grain:** One row per metric_key.  
**Rows in this build:** 30

Headline metrics used by the dashboard and the executive report. Every row carries its definition in the description column.

| column | type |
| --- | --- |
| `metric_key` | `VARCHAR` |
| `metric_name` | `VARCHAR` |
| `metric_value` | `DOUBLE` |
| `metric_text` | `VARCHAR` |
| `unit` | `VARCHAR` |
| `description` | `VARCHAR` |

### `mart_exposure_outcomes`

**Purpose:** Gold table  
**Grain:** n/a  
**Rows in this build:** 22

| column | type |
| --- | --- |
| `analysis_id` | `VARCHAR` |
| `outcome` | `VARCHAR` |
| `predictor` | `VARCHAR` |
| `method` | `VARCHAR` |
| `n` | `BIGINT` |
| `estimate` | `DOUBLE` |
| `ci_low` | `DOUBLE` |
| `ci_high` | `DOUBLE` |
| `notes` | `VARCHAR` |

### `mart_exposure_outcomes_ols`

**Purpose:** Gold table  
**Grain:** n/a  
**Rows in this build:** 11

| column | type |
| --- | --- |
| `model_id` | `VARCHAR` |
| `model_description` | `VARCHAR` |
| `term` | `VARCHAR` |
| `estimate` | `DOUBLE` |
| `std_error` | `DOUBLE` |
| `ci_low` | `DOUBLE` |
| `ci_high` | `DOUBLE` |
| `n` | `BIGINT` |
| `r_squared` | `DOUBLE` |
| `adj_r_squared` | `DOUBLE` |

### `mart_industry_wage_index`

**Purpose:** Industry wage index mart  
**Grain:** One row per CES wage series and month.  
**Rows in this build:** 285

Average hourly earnings indexed to the first month = 100, with YoY change.

| column | type |
| --- | --- |
| `series_key` | `VARCHAR` |
| `industry_name` | `VARCHAR` |
| `period_date` | `DATE` |
| `hourly_earnings_usd` | `DOUBLE` |
| `wage_index` | `DOUBLE` |
| `yoy_change` | `DOUBLE` |

### `mart_mexico_vs_us`

**Purpose:** Mexico vs US mart  
**Grain:** One row per role with data in either country.  
**Rows in this build:** 12

Employment, wage ratios and exposure. Mexico SINCO mapping is coarse.

| column | type |
| --- | --- |
| `role_id` | `VARCHAR` |
| `role_name` | `VARCHAR` |
| `role_family` | `VARCHAR` |
| `is_derived` | `BOOLEAN` |
| `us_employment` | `DOUBLE` |
| `mx_employment` | `DOUBLE` |
| `mx_to_us_employment_ratio` | `DOUBLE` |
| `us_median_wage_usd` | `DOUBLE` |
| `mx_median_income_mxn` | `DOUBLE` |
| `mx_median_income_usd` | `DOUBLE` |
| `us_to_mx_wage_ratio` | `DOUBLE` |
| `overall_exposure_index` | `DOUBLE` |
| `automation_index` | `DOUBLE` |
| `augmentation_index` | `DOUBLE` |

### `mart_posting_duplicates`

**Purpose:** Posting duplicate groups  
**Grain:** One row per canonical posting group with >= 2 postings.  
**Rows in this build:** 226

Canonical key is employer + title + country + month. Cross-source groups are the candidates for de-duplication; within-source groups are reposts.

| column | type |
| --- | --- |
| `canonical_key` | `VARCHAR` |
| `company_norm` | `VARCHAR` |
| `title_norm` | `VARCHAR` |
| `country_key` | `VARCHAR` |
| `posted_month` | `TIMESTAMP` |
| `n_postings` | `BIGINT` |
| `n_tech_postings` | `HUGEINT` |
| `n_sources` | `BIGINT` |
| `sources` | `VARCHAR` |
| `n_roles` | `BIGINT` |
| `first_month` | `TIMESTAMP` |
| `last_month` | `TIMESTAMP` |
| `example_posting_id` | `VARCHAR` |
| `example_posting_id_2` | `VARCHAR` |
| `is_cross_source` | `BOOLEAN` |

### `mart_posting_forecast`

**Purpose:** Posting forecast mart  
**Grain:** One row per series and month (history + 12-month forecast).  
**Rows in this build:** 2,033

Produced by scripts/run_forecasts.py, not dbt. Methods are backtested against a naive baseline; intervals are approximate 95% bands.

| column | type |
| --- | --- |
| `series_type` | `VARCHAR` |
| `series_id` | `VARCHAR` |
| `series_name` | `VARCHAR` |
| `month` | `TIMESTAMP` |
| `actual` | `DOUBLE` |
| `forecast` | `DOUBLE` |
| `lower_95` | `DOUBLE` |
| `upper_95` | `DOUBLE` |
| `method` | `VARCHAR` |
| `backtest_mae` | `DOUBLE` |
| `backtest_mape` | `DOUBLE` |
| `backtest_smape` | `DOUBLE` |
| `backtest_mase` | `DOUBLE` |
| `naive_mae` | `DOUBLE` |
| `trained_through` | `DATE` |

### `mart_posting_trends`

**Purpose:** Posting trend mart  
**Grain:** One row per country, role and month.  
**Rows in this build:** 4,097

Postings, 3-month average, YoY growth and country tech share.

| column | type |
| --- | --- |
| `country_key` | `VARCHAR` |
| `role_key` | `VARCHAR` |
| `posted_month` | `TIMESTAMP` |
| `postings` | `BIGINT` |
| `companies` | `BIGINT` |
| `remote_share` | `DOUBLE` |
| `salary_observations` | `BIGINT` |
| `country_total_postings` | `BIGINT` |
| `country_tech_postings` | `BIGINT` |
| `country_tech_posting_share` | `DOUBLE` |
| `country_remote_postings` | `BIGINT` |
| `postings_3m_avg` | `DOUBLE` |
| `postings_12m_ago` | `BIGINT` |
| `yoy_growth` | `DOUBLE` |

### `mart_role_ai_exposure`

**Purpose:** AI exposure mart  
**Grain:** One row per technology role.  
**Rows in this build:** 14

Blended exposure, automation, augmentation, salary and posting demand. Exposure coverage reports the share of role employment with a measure.

| column | type |
| --- | --- |
| `role_id` | `VARCHAR` |
| `role_name` | `VARCHAR` |
| `role_family` | `VARCHAR` |
| `is_derived` | `BOOLEAN` |
| `official_measurement` | `VARCHAR` |
| `official_employment_2025` | `DOUBLE` |
| `official_median_wage_usd` | `DOUBLE` |
| `projected_employment_2035` | `DOUBLE` |
| `projected_change_pct` | `DOUBLE` |
| `projected_annual_openings` | `DOUBLE` |
| `overall_exposure_index` | `DOUBLE` |
| `automation_index` | `DOUBLE` |
| `augmentation_index` | `DOUBLE` |
| `human_judgment_index` | `DOUBLE` |
| `exposure_coverage` | `DOUBLE` |
| `exposure_band` | `VARCHAR` |
| `net_automation_pressure` | `DOUBLE` |
| `augmentation_advantage` | `DOUBLE` |
| `postings_last_12_months` | `BIGINT` |
| `us_postings_last_12_months` | `BIGINT` |
| `mx_postings_last_12_months` | `BIGINT` |
| `latest_posting_month` | `TIMESTAMP` |
| `salary_observations` | `BIGINT` |
| `median_salary_usd` | `DOUBLE` |
| `exposure_rank_pct` | `DOUBLE` |
| `automation_rank_pct` | `DOUBLE` |
| `augmentation_rank_pct` | `DOUBLE` |
| `pressure_tier` | `VARCHAR` |

### `mart_role_demand_vs_employment`

**Purpose:** Demand vs employment mart  
**Grain:** One row per technology role.  
**Rows in this build:** 14

Compares posting share with official employment share. demand_concentration > 1 means more posting demand than employment share. Roles without a dedicated SOC have no official denominator.

| column | type |
| --- | --- |
| `role_id` | `VARCHAR` |
| `role_name` | `VARCHAR` |
| `role_family` | `VARCHAR` |
| `is_derived` | `BOOLEAN` |
| `official_measurement` | `VARCHAR` |
| `official_employment_2025` | `DOUBLE` |
| `postings_last_12m` | `HUGEINT` |
| `postings_per_1000_workers` | `DOUBLE` |
| `employment_share` | `DOUBLE` |
| `posting_share` | `DOUBLE` |
| `demand_concentration` | `DOUBLE` |
| `official_median_wage_usd` | `DOUBLE` |
| `projected_change_pct` | `DOUBLE` |
| `overall_exposure_index` | `DOUBLE` |
| `automation_index` | `DOUBLE` |
| `augmentation_index` | `DOUBLE` |

### `mart_role_momentum`

**Purpose:** Role momentum mart  
**Grain:** One row per technology role.  
**Rows in this build:** 14

Posting change, BLS projection, exposure and a heuristic momentum score (50% posting momentum, 50% projected growth) with a quadrant label.

| column | type |
| --- | --- |
| `role_id` | `VARCHAR` |
| `role_name` | `VARCHAR` |
| `role_family` | `VARCHAR` |
| `postings_last_12m` | `HUGEINT` |
| `postings_prior_12m` | `HUGEINT` |
| `posting_change` | `DOUBLE` |
| `projected_change_pct` | `DOUBLE` |
| `overall_exposure_index` | `DOUBLE` |
| `automation_index` | `DOUBLE` |
| `augmentation_index` | `DOUBLE` |
| `momentum_score` | `DOUBLE` |
| `momentum_quadrant` | `VARCHAR` |
| `momentum_band` | `VARCHAR` |

### `mart_salary_benchmarks`

**Purpose:** Salary benchmark mart  
**Grain:** One row per role, country, source, currency and year.  
**Rows in this build:** 549

Median and IQR in local currency and USD; plausible observations only.

| column | type |
| --- | --- |
| `role_key` | `VARCHAR` |
| `country_key` | `VARCHAR` |
| `source` | `VARCHAR` |
| `salary_currency` | `VARCHAR` |
| `salary_year` | `INTEGER` |
| `observations` | `BIGINT` |
| `median_salary_local` | `DOUBLE` |
| `p25_salary_local` | `DOUBLE` |
| `p75_salary_local` | `DOUBLE` |
| `median_salary_usd` | `DOUBLE` |
| `p25_salary_usd` | `DOUBLE` |
| `p75_salary_usd` | `DOUBLE` |

### `mart_salary_evolution`

**Purpose:** Salary evolution mart  
**Grain:** One row per role and year.  
**Rows in this build:** 96

Median, p25 and p75 explicit salary in USD with year-over-year change. Small samples are kept but should be read with the observations count.

| column | type |
| --- | --- |
| `role_key` | `VARCHAR` |
| `salary_year` | `INTEGER` |
| `observations` | `BIGINT` |
| `median_salary_usd` | `DOUBLE` |
| `p25_salary_usd` | `DOUBLE` |
| `p75_salary_usd` | `DOUBLE` |
| `prior_median_salary_usd` | `DOUBLE` |
| `prior_observations` | `BIGINT` |
| `yoy_change` | `DOUBLE` |

### `mart_skill_cooccurrence`

**Purpose:** Skill co-occurrence mart  
**Grain:** One row per unordered skill pair (>= 20 postings).  
**Rows in this build:** 1,391

Support, directional confidence and lift. Lift > 1 means the pair appears together more than independence predicts; this is association, not causation.

| column | type |
| --- | --- |
| `skill_a` | `VARCHAR` |
| `skill_a_name` | `VARCHAR` |
| `skill_a_category` | `VARCHAR` |
| `skill_a_is_ai` | `BOOLEAN` |
| `skill_b` | `VARCHAR` |
| `skill_b_name` | `VARCHAR` |
| `skill_b_category` | `VARCHAR` |
| `skill_b_is_ai` | `BOOLEAN` |
| `n_pairs` | `BIGINT` |
| `n_postings_a` | `BIGINT` |
| `n_postings_b` | `BIGINT` |
| `total_postings` | `BIGINT` |
| `support` | `DOUBLE` |
| `confidence_a_to_b` | `DOUBLE` |
| `confidence_b_to_a` | `DOUBLE` |
| `lift` | `DOUBLE` |

### `mart_skill_momentum`

**Purpose:** Skill momentum mart  
**Grain:** One row per skill and year.  
**Rows in this build:** 521

Annual penetration, YoY and 3-year change and a descriptive trend label on a single posting source, so source-mix changes cannot look like skill growth.

| column | type |
| --- | --- |
| `year` | `INTEGER` |
| `skill_id` | `VARCHAR` |
| `skill_name` | `VARCHAR` |
| `category` | `VARCHAR` |
| `is_ai_related` | `BOOLEAN` |
| `is_legacy` | `BOOLEAN` |
| `postings_with_skill` | `BIGINT` |
| `tech_postings` | `BIGINT` |
| `penetration` | `DOUBLE` |
| `prior_postings` | `BIGINT` |
| `prior_penetration` | `DOUBLE` |
| `penetration_3y_ago` | `DOUBLE` |
| `postings_3y_ago` | `BIGINT` |
| `yoy_change` | `DOUBLE` |
| `change_3y` | `DOUBLE` |
| `is_reliable` | `BOOLEAN` |
| `trend_label` | `VARCHAR` |
| `yoy_rank` | `BIGINT` |

### `mart_skill_pair_trends`

**Purpose:** Skill pair trends mart  
**Grain:** One row per year and unordered skill pair (>= 20 postings).  
**Rows in this build:** 3,197

Support, lift, year-over-year lift change and AI-pair flags. Association, not causation, and mentions are not proficiency.

| column | type |
| --- | --- |
| `year` | `INTEGER` |
| `skill_a` | `VARCHAR` |
| `skill_a_name` | `VARCHAR` |
| `skill_a_is_ai` | `BOOLEAN` |
| `skill_b` | `VARCHAR` |
| `skill_b_name` | `VARCHAR` |
| `skill_b_is_ai` | `BOOLEAN` |
| `n_pairs` | `BIGINT` |
| `n_postings_a` | `BIGINT` |
| `n_postings_b` | `BIGINT` |
| `tech_postings` | `BIGINT` |
| `support` | `DOUBLE` |
| `lift` | `DOUBLE` |
| `is_ai_pair` | `BOOLEAN` |
| `is_both_ai` | `BOOLEAN` |
| `prior_year_lift` | `DOUBLE` |
| `lift_yoy_change` | `DOUBLE` |
| `lift_rank_in_year` | `BIGINT` |
| `volume_rank_in_year` | `BIGINT` |

### `mart_skill_role_matrix`

**Purpose:** Skill-role matrix mart  
**Grain:** One row per role and skill (>= 10 postings).  
**Rows in this build:** 560

Skill penetration within a role and the skill's rank in that role.

| column | type |
| --- | --- |
| `role_id` | `VARCHAR` |
| `role_name` | `VARCHAR` |
| `skill_id` | `VARCHAR` |
| `skill_name` | `VARCHAR` |
| `category` | `VARCHAR` |
| `is_ai_related` | `BOOLEAN` |
| `postings_with_skill` | `BIGINT` |
| `role_postings` | `BIGINT` |
| `penetration` | `DOUBLE` |
| `skill_rank_in_role` | `BIGINT` |

### `mart_skill_role_shift`

**Purpose:** Skill-role shift mart  
**Grain:** One row per year, skill and role.  
**Rows in this build:** 4,285

Role composition of each skill, with 3-year share change and role rank.

| column | type |
| --- | --- |
| `year` | `INTEGER` |
| `skill_id` | `VARCHAR` |
| `skill_name` | `VARCHAR` |
| `is_ai_related` | `BOOLEAN` |
| `role_id` | `VARCHAR` |
| `role_name` | `VARCHAR` |
| `postings` | `BIGINT` |
| `skill_postings` | `HUGEINT` |
| `role_share` | `DOUBLE` |
| `role_share_3y_ago` | `DOUBLE` |
| `share_change_3y` | `DOUBLE` |
| `role_rank` | `BIGINT` |

### `mart_skill_salary`

**Purpose:** Skill salary mart  
**Grain:** One row per skill (>= 20 salary observations).  
**Rows in this build:** 55

Median, p25 and p75 explicit salary in USD and the premium versus all salary postings. Samples overlap and are not adjusted for role, seniority or country.

| column | type |
| --- | --- |
| `skill_id` | `VARCHAR` |
| `skill_name` | `VARCHAR` |
| `category` | `VARCHAR` |
| `analysis_group` | `VARCHAR` |
| `is_ai_related` | `BOOLEAN` |
| `n_observations` | `BIGINT` |
| `median_salary_usd` | `DOUBLE` |
| `p25_salary_usd` | `DOUBLE` |
| `p75_salary_usd` | `DOUBLE` |
| `overall_median_salary_usd` | `DOUBLE` |
| `premium_vs_all` | `DOUBLE` |
| `is_reliable` | `BOOLEAN` |

### `mart_skill_trends`

**Purpose:** Skill trend mart  
**Grain:** One row per country, skill and month.  
**Rows in this build:** 18,265

Posting counts, penetration, 3-month average, YoY growth and monthly rank.

| column | type |
| --- | --- |
| `country_key` | `VARCHAR` |
| `skill_key` | `VARCHAR` |
| `posted_month` | `TIMESTAMP` |
| `skill_name` | `VARCHAR` |
| `category` | `VARCHAR` |
| `analysis_group` | `VARCHAR` |
| `is_ai_related` | `BOOLEAN` |
| `is_legacy` | `BOOLEAN` |
| `postings_with_skill` | `HUGEINT` |
| `total_postings` | `HUGEINT` |
| `posting_penetration` | `DOUBLE` |
| `postings_3m_avg` | `DOUBLE` |
| `postings_12m_ago` | `HUGEINT` |
| `yoy_growth` | `DOUBLE` |
| `monthly_skill_rank` | `BIGINT` |

### `mart_source_quality_scorecard`

**Purpose:** Posting source quality scorecard  
**Grain:** One row per posting source.  
**Rows in this build:** 6

Measured coverage, disclosure, richness, freshness and duplication, plus a weighted percentile score. The score ranks collected sources; it is not a representativeness measure.

| column | type |
| --- | --- |
| `source_key` | `VARCHAR` |
| `source_name` | `VARCHAR` |
| `source_status` | `VARCHAR` |
| `source_limitations` | `VARCHAR` |
| `postings` | `BIGINT` |
| `tech_postings` | `HUGEINT` |
| `tech_share` | `DOUBLE` |
| `country_identified_share` | `DOUBLE` |
| `remote_share` | `DOUBLE` |
| `salary_disclosed_share` | `DOUBLE` |
| `salary_period_assumed_share` | `DOUBLE` |
| `salary_plausible_share` | `DOUBLE` |
| `avg_skills_per_posting` | `DOUBLE` |
| `median_description_chars` | `DOUBLE` |
| `role_count` | `BIGINT` |
| `country_count` | `BIGINT` |
| `months_observed` | `BIGINT` |
| `first_month` | `TIMESTAMP` |
| `last_month` | `TIMESTAMP` |
| `freshness_days` | `BIGINT` |
| `duplicate_share` | `DOUBLE` |
| `cross_source_duplicate_share` | `DOUBLE` |
| `p_country_coverage` | `DOUBLE` |
| `p_salary_disclosure` | `DOUBLE` |
| `p_skill_richness` | `DOUBLE` |
| `p_role_diversity` | `DOUBLE` |
| `p_freshness` | `DOUBLE` |
| `p_uniqueness` | `DOUBLE` |
| `quality_score` | `DOUBLE` |
| `quality_rank` | `BIGINT` |

## Observability tables and views

Operational metadata written by `src/tech_jobs/observability.py` and `scripts/obs.py`. See [DATA_OBSERVABILITY.md](DATA_OBSERVABILITY.md).

### `observability.anomalies` (base table)

**Purpose:** Detected anomalies  
**Grain:** One row per anomaly_id.  
**Rows in this build:** 0

Explainable alerts: type, severity, observed value, expected range, message and time.

| column | type |
| --- | --- |
| `anomaly_id` | `VARCHAR` |
| `run_id` | `VARCHAR` |
| `detected_at` | `TIMESTAMP` |
| `source_name` | `VARCHAR` |
| `dataset_name` | `VARCHAR` |
| `anomaly_type` | `VARCHAR` |
| `severity` | `VARCHAR` |
| `observed_value` | `DOUBLE` |
| `expected_low` | `DOUBLE` |
| `expected_high` | `DOUBLE` |
| `message` | `VARCHAR` |
| `details_json` | `VARCHAR` |

### `observability.dataset_metrics` (base table)

**Purpose:** Dataset metrics  
**Grain:** One row per run, source, dataset and batch.  
**Rows in this build:** 73

Records, duplicates, nulls, columns, schema hash, freshness and write time.

| column | type |
| --- | --- |
| `run_id` | `VARCHAR` |
| `source_name` | `VARCHAR` |
| `dataset_name` | `VARCHAR` |
| `batch_id` | `VARCHAR` |
| `written_at` | `TIMESTAMP` |
| `recorded_at` | `TIMESTAMP` |
| `records_read` | `BIGINT` |
| `records_written` | `BIGINT` |
| `records_rejected` | `BIGINT` |
| `duplicate_count` | `BIGINT` |
| `null_count` | `BIGINT` |
| `column_count` | `BIGINT` |
| `schema_hash` | `VARCHAR` |
| `schema_version` | `VARCHAR` |
| `data_freshness_hours` | `DOUBLE` |
| `processing_duration_seconds` | `DOUBLE` |
| `snapshot_date` | `VARCHAR` |
| `source_url` | `VARCHAR` |

### `observability.pipeline_runs` (base table)

**Purpose:** Pipeline run registry  
**Grain:** One row per run_id.  
**Rows in this build:** 29

Status, timings, environment, git commit, source and row counts, error details. Imported history is marked imported-manifest.

| column | type |
| --- | --- |
| `run_id` | `VARCHAR` |
| `pipeline_name` | `VARCHAR` |
| `execution_status` | `VARCHAR` |
| `started_at` | `TIMESTAMP` |
| `completed_at` | `TIMESTAMP` |
| `duration_seconds` | `DOUBLE` |
| `execution_environment` | `VARCHAR` |
| `git_commit` | `VARCHAR` |
| `host` | `VARCHAR` |
| `sources_attempted` | `BIGINT` |
| `sources_succeeded` | `BIGINT` |
| `sources_failed` | `BIGINT` |
| `datasets_written` | `BIGINT` |
| `rows_written` | `BIGINT` |
| `error_type` | `VARCHAR` |
| `error_message` | `VARCHAR` |
| `metadata_json` | `VARCHAR` |
| `recorded_at` | `TIMESTAMP` |

### `observability.quality_by_run` (view)

**Purpose:** Quality summary view  
**Grain:** One row per run_id.  
**Rows in this build:** 2

Passed, warned and failed dbt checks per run.

| column | type |
| --- | --- |
| `run_id` | `VARCHAR` |
| `checks` | `BIGINT` |
| `passed` | `HUGEINT` |
| `warnings` | `HUGEINT` |
| `failed` | `HUGEINT` |
| `avg_execution_seconds` | `DOUBLE` |
| `last_recorded_at` | `TIMESTAMP` |

### `observability.quality_results` (base table)

**Purpose:** dbt quality history  
**Grain:** One row per run_id and dbt test.  
**Rows in this build:** 274

Status, severity, failures, execution time and message from dbt artifacts.

| column | type |
| --- | --- |
| `run_id` | `VARCHAR` |
| `test_unique_id` | `VARCHAR` |
| `dataset_name` | `VARCHAR` |
| `check_name` | `VARCHAR` |
| `status` | `VARCHAR` |
| `severity` | `VARCHAR` |
| `failures` | `BIGINT` |
| `execution_time_seconds` | `DOUBLE` |
| `message` | `VARCHAR` |
| `recorded_at` | `TIMESTAMP` |

### `observability.source_events` (base table)

**Purpose:** Source execution events  
**Grain:** One row per run_id and source.  
**Rows in this build:** 28

Per-source attempt with status, duration, rows and error.

| column | type |
| --- | --- |
| `run_id` | `VARCHAR` |
| `source_name` | `VARCHAR` |
| `started_at` | `TIMESTAMP` |
| `finished_at` | `TIMESTAMP` |
| `duration_seconds` | `DOUBLE` |
| `status` | `VARCHAR` |
| `rows_written` | `BIGINT` |
| `dataset_count` | `BIGINT` |
| `error_type` | `VARCHAR` |
| `error_message` | `VARCHAR` |
| `recorded_at` | `TIMESTAMP` |

### `observability.source_health` (base table)

**Purpose:** Source health  
**Grain:** One row per source.  
**Rows in this build:** 16

Last attempt and success, consecutive failures, rows last run, rolling median and volume change.

| column | type |
| --- | --- |
| `source_name` | `VARCHAR` |
| `last_attempt_at` | `TIMESTAMP` |
| `last_success_at` | `TIMESTAMP` |
| `last_status` | `VARCHAR` |
| `consecutive_failures` | `BIGINT` |
| `runs_observed` | `BIGINT` |
| `rows_last_run` | `BIGINT` |
| `rows_median_last5` | `DOUBLE` |
| `volume_change_pct` | `DOUBLE` |
| `refreshed_at` | `TIMESTAMP` |
