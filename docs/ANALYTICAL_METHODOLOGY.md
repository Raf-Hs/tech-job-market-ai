# Analytical Methodology

This document defines every analytical construct in the warehouse, its formula,
its weights, its assumptions and its limits. All weights live in
`dbt_project/dbt_project.yml` under `vars`, so a sensitivity run is a one-line
change followed by `dbt build`.

## 1. Evidence hierarchy

The project deliberately separates five kinds of evidence. They are never mixed
silently.

| Evidence type | Examples here | What it can support | What it cannot |
| --- | --- | --- | --- |
| Official statistics | BLS OEWS, CES, JOLTS; INEGI ENOE; ILOSTAT | Levels, wages, structure, historical change | Task-level AI impact |
| Official projections | BLS Employment Projections 2025-2035 | Model-based outlook scenarios | Forecasts or causal claims |
| Official occupational database | O*NET 29.3 | Task content, skills, work context | Market demand |
| Research estimates | Eloundou et al. (2023), Felten et al. (2021) | Relative AI exposure | Displacement, productivity or wages |
| Posting observations | Remotive, Arbeitnow, Remote OK, HN | Demand mix, skill mentions, disclosed salaries | Representative labour demand |

Job postings are a **non-probability sample**. They over-represent remote,
English-language, startup and tech-heavy employers. They are used for relative
trends and skill mix, never as a count of the labour market.

## 2. Occupation and role taxonomy

The analytical unit is a **16-role taxonomy** (`seeds/role_taxonomy.csv`):
14 technology roles, data entry (automation contrast) and non-technology.

Because no official classification isolates modern roles, two mappings exist:

1. `occupation_soc.csv` maps 21 SOC codes to roles for descriptive joins. A SOC
   may support several roles (for example, 15-1252 supports both software
   development and ML/AI engineering as a proxy).
2. `soc_role_primary.csv` assigns **exactly one owner** to each SOC. Official
   employment and projections are summed only over primary ownership, so role
   totals add up to the measured total without double counting.

Roles without a dedicated SOC (`data_analysis`, `ml_ai_engineering`) have **null**
official employment rather than an invented number. Their demand is measured
from postings.

## 3. AI exposure

### 3.1 Components

**Eloundou et al. (2023), GPT exposure.** The published occupation-level ratings
define `beta` as direct exposure (E1) and `gamma` as overall exposure. The
complementary component is:

```
E1 = beta            (direct exposure)
E2 = gamma - beta    (complementary exposure; non-negative in the data)
```

E2 measures tasks where AI can support rather than replace human work.

**Felten et al. (2021), AIOE.** A standardised relative index of AI application
overlap with O*NET abilities. It is converted to a percentile within the AIOE
universe.

**O*NET features (29.3).** Ratings on a 1-5 scale are divided by 5:

```
cognitive_profile   = mean(importance of analytical, decision, planning,
                            critical-thinking, mathematics, systems-analysis elements) / 5
routine_intensity   = mean(context ratings of repeating tasks, pace set by
                            equipment, degree of automation) / 5
human_judgment      = mean(importance of judgment, social perceptiveness,
                            negotiation, persuasion, caring, interpreting meaning) / 5
social_interaction  = mean(contact, face-to-face, coordinating others) / 5
physical_intensity  = mean(physical activities, handling objects, operating equipment) / 5
```

### 3.2 Composite indices

All three are bounded 0-1.

```
overall_exposure = 0.65 * Eloundou_gamma + 0.35 * AIOE_percentile

automation    = 0.55 * percentile(E1) + 0.45 * routine_intensity
augmentation  = 0.55 * percentile(E2) + 0.45 * cognitive_profile

net_automation_pressure = automation - augmentation
augmentation_advantage  = augmentation - automation
```

Percentiles are computed across the full SOC universe of the relevant source, so
they are relative ranks, not absolute probabilities.

**Missing components.** When a SOC lacks AIOE (for example, a newly created SOC),
the overall exposure renormalises over available components:

```
overall = (0.65*gamma + 0.35*aioe) / (0.65*[gamma present] + 0.35*[aioe present])
```

This is not imputation: no value is invented, and the role mart reports
`exposure_coverage` (share of role employment with a measure). When AIOE is
missing, overall exposure equals Eloundou gamma and is less comparable.

### 3.3 SOC revision crosswalk

Felten AIOE is published on **2010 SOC** codes while O*NET and Eloundou use
**2018 SOC**. `seeds/soc_2010_to_2018.csv` maps the technology codes (for
example, 15-1132 and 15-1133 -> 15-1252). Many-to-one mappings are averaged.
This is a documented approximation, and because percentiles are averaged for
those codes, AIOE values for merged SOCs are slightly smoothed.

### 3.4 Bands

| Band | Threshold |
| --- | --- |
| Very high | >= 0.80 |
| High | >= 0.65 |
| Moderate | >= 0.45 |
| Low | < 0.45 |

Because exposure is relative, a high band means "high relative to the measured
occupational universe", not "80% of the job will be automated".

## 4. Automation, augmentation and human judgment

The framework distinguishes:

- **Automation potential:** direct exposure plus routine task structure. Tasks
  are repetition-heavy, equipment-paced or already automated.
- **Augmentation potential:** complementary exposure plus cognitive task
  profile. Tasks are analytical and AI can raise output per worker.
- **Human judgment:** tasks where judgment, social perceptiveness, negotiation,
  persuasion and care are important. These are the least substitutable.

They are **not opposites**: across technology roles automation and augmentation
correlate -0.64 in this snapshot. A role can be high in both (QA) or low in both
(IT support).

### Displacement risk (heuristic, not a probability)

```
risk_score = 0.45 * automation
           + 0.30 * overall_exposure
           + 0.25 * (1 - augmentation)
```

It is ranked into quartiles. The score combines relative indices with an explicit
normative weighting; it must not be read as the probability that a job disappears.
It exists to order roles for discussion, and its weights are testable.

## 5. Official employment and outlook

- **OEWS 2025 national cross-industry** provides employment, mean/median wages and
  percentiles by SOC. OEWS is a survey with relative standard errors; RSEs are
  retained in `dim_occupation`.
- **BLS projections 2025-2035** provide base and projected employment, annual
  openings and median wages. They are scenarios produced by BLS models, not
  forecasts, and they are labelled as projections everywhere.
- Role aggregates use employment-weighted means for wages and simple sums for
  employment and openings.

## 6. Posting data

### 6.1 Collection and deduplication

Four public sources are collected: Remotive and Remote OK (current feeds),
Arbeitnow (paged API) and Hacker News "Who is hiring?" threads via Algolia,
2019-present. Each posting gets a deterministic `posting_id` of
`source:source_id`. Skill rows are deduplicated per posting and skill.

### 6.2 Classification

- **Role:** ordered regex rules (`role_title_rules.csv`), highest priority first.
  The first match wins, so "ML platform engineer" is ML/AI engineering, not
  DevOps.
- **Country:** ordered location rules (`country_location_rules.csv`). Postings
  with no identifiable location are `XX` (unknown/global), which is honest but
  large (58% of the combined panel).
- **Skills:** curated regex taxonomy (`skills.csv`) applied to the description.
  A skill is counted once per posting. `is_ai_related` marks AI skills, and
  `ai_generic` matches broad mentions of "AI".

### 6.3 Salaries

Salary extraction is conservative: a number must have a currency symbol/code or
a `k` suffix. Periods are detected from words ("per hour", "annual"); when absent
they are assumed from currency and magnitude (hourly below 1,000 for USD/EUR/GBP;
monthly below 1,000,000 for MXN/INR), and flagged `salary_period_assumed`.
Annualisation uses 2,080 hours, 260 days, 52 weeks, 26 biweekly periods or 12
months.

Conversion to USD uses the **World Bank official exchange rate** (`PA.NUS.FCRF`,
latest year) for each currency. This is an annual average, not a purchasing-power
adjustment. A PPP conversion factor is also ingested for context.

**Plausibility bounds:** an observation is `is_plausible` when its annual USD
midpoint is between **5,000 and 1,500,000**. Free-text extraction occasionally
mistakes a bare number range for a salary; the bounds keep those errors out of
medians. Raw values are retained in the fact with the flag. Country salary
medians are only published with at least 10 observations.

Only postings with an explicit salary are observed (about 10% of tech postings),
so salary results describe a self-selected subset.

## 7. Country comparison

Countries: United States, Mexico, Canada, United Kingdom, Germany and India
(`seeds/countries.csv`), plus XX for unknown. Comparable measures are sourced as
follows:

- Macro context: World Bank (GDP per capita, unemployment, labour-force
  participation, internet use, R&D, population).
- Occupational structure: ILOSTAT, one-digit ISCO-08. Canada's series stops in
  2014, which is why its professional-share value is missing.
- Posting demand and salaries: the four posting sources, with the sample caveat.
- Mexico detail: INEGI ENOE.

Posting-weighted AI exposure uses the role exposure of each posting's role,
weighted by postings. It describes the composition of postings, not the country's
whole labour market.

## 8. Mexico

INEGI ENOE 2026 Q2 microdata are aggregated by SINCO occupation. Income is
self-reported monthly pesos (`p6b2` is the amount and `p6b1` the period; periods
1-4 are monthly, biweekly, weekly and daily, converted to monthly). The SINCO
crosswalk is coarse: `2271` combines software developers and analysts, `2272`
combines database and network administration. Technology employment is the sum
of mapped codes (558,414) and the median income is employment-weighted.

Mexico-US wage ratios use OEWS median wages for the US and annualised ENOE
medians converted at the official rate for Mexico. They compare nominal medians
for broad occupational groups, not equal work or equal cost of living.

## 9. Labour-market context

CES gives Information-sector employees (2,739 thousand in November 2026 in this
snapshot). JOLTS gives openings, hires, quits and layoffs. Both are sector
aggregates, not technology occupations, and preliminary values are revised.

## 10. What the analysis does not claim

- Exposure is not displacement, and the indices are not probabilities.
- Posting trends are not market-wide hiring trends.
- BLS projections are scenarios, not forecasts.
- The country comparison is limited by source skew and by the XX category.
- Salary results describe postings that disclose pay.
- Causal effects of AI on employment are not identified by this design.

## 11. Validation performed

- dbt schema and singular tests on keys, ranges and non-negative values.
- Pytest integration tests: fact grain uniqueness, referential integrity,
  bounded indices, full role exposure coverage, automation/augmentation not
  perfectly correlated, Mexico data present, no fabricated official employment,
  KPI completeness, zero failed quality checks.
- Cross-source triangulation: Eloundou and Felten are two independent research
  measures; OEWS and projections are separate BLS products; Mexico is measured
  independently from US data.
- Sanity checks on magnitude: salary medians, exchange rates and employment
  totals were compared against published orders of magnitude.

## 12. Reproducing a sensitivity analysis

```yaml
# dbt_project/dbt_project.yml
vars:
  eloundou_weight: 0.5
  felten_weight: 0.5
```

Then `dbt build` and compare `mart_role_ai_exposure` ranks. Rankings that survive
weight changes are robust; those that do not are flagged as weight-sensitive.
