# Comparisons

> Generated from the 2026-12-05 warehouse snapshot. Every table is reproducible
> from the Gold marts named in each section.

## 1. Industry wages: technology still pays a premium

`mart_industry_wage_index` indexes CES average hourly earnings to the first
observed month (January 2015 = 100).

| Series | Latest month | Hourly earnings | Index (2015=100) | YoY |
| --- | --- | ---: | ---: | ---: |
| Information sector | 2026-11 | $55.58 | 161.0 | +4.0% |
| Computer systems design | 2026-10 | $63.60 | 147.0 | +0.9% |

Information-sector pay is about **61% higher than in 2015**; computer systems
design pay is about **47% higher**. Information-sector wage growth re-accelerated
to +4.0% year over year, while computer systems design is nearly flat (+0.9%).
Wages are rising even while Information employment is 12% below its 2022 peak:
the sector is shrinking in headcount, not in pay.

## 2. Salary evolution by role

`mart_salary_evolution`, explicit postings only, roles with at least 20
observations in both years.

| Role | 2025 median (USD) | YoY | Observations |
| --- | ---: | ---: | ---: |
| DevOps and cloud | 170,000 | n/a | 31 |
| Cybersecurity | 160,000 | +7.7% | 25 |
| Other computer occupations | 160,000 | +18.3% | 68 |
| Software development | 140,773 | +0.9% | 214 |
| ML and AI engineering | 125,000 | -6.0% | 39 |
| IT management | 87,360 | n/a | 30 |

**Caution:** these are medians of a self-selected sample of postings that
disclose pay. A YoY change is only published when both years have at least 20
observations; "n/a" means the prior year was too small. Software development
(+0.9% on 214 observations) is the most reliable line.

## 3. Role momentum: observed demand vs official outlook

`mart_role_momentum` combines the posting change (latest 12 months vs prior 12)
with the BLS 2025-2035 projection. The momentum score is a heuristic ranking,
not a forecast.

| Role | Posting change | BLS projection | Momentum score | Quadrant |
| --- | ---: | ---: | ---: | --- |
| Computer research | +250% | +21.8% | 0.92 | Growing and augmenting |
| Data science | +18.4% | +26.5% | 0.73 | Growing and augmenting |
| IT management | +28.0% | +15.8% | 0.69 | Growing and augmenting |
| QA and testing | +133% | +5.7% | 0.65 | Growing and automating |
| IT support | +1,133% | -2.7% | 0.58 | Mixed and automating |
| Cybersecurity | +4.9% | +21.0% | 0.54 | Growing and augmenting |
| Data engineering | +36.5% | +4.4% | 0.50 | Growing and automating |
| Software development | -12.1% | +8.9% | 0.38 | Mixed and automating |
| DevOps and cloud | +17.0% | +0.2% | 0.31 | Growing and automating |
| Systems analysis | -100% | +7.9% | 0.31 | Mixed but augmenting |
| Data and business analysis | +8.8% | n/a | 0.15 | Growing and augmenting |
| ML and AI engineering | -6.1% | n/a | 0.08 | Mixed but augmenting |

The widest disagreement is **software development**: postings fell 12% while BLS
projects +8.9% employment growth. The two measures cover different things
(posting volume vs headcount), and the posting sample is biased. IT support's
posting change is large only because the prior base was tiny (3 postings).

## 4. Skill specialisation by country

`mart_country_skill_specialization`: location quotient (LQ) = country skill
share / global skill share in the latest 12 months. LQ > 1 means the skill is
over-represented.

| Country | Over-represented skills (LQ, top 5 by volume) |
| --- | --- |
| United States | React 1.36, TypeScript 1.34, PostgreSQL 1.30, AWS 1.26, AI mention 1.04 |
| Canada | JavaScript 1.77, React 1.60, AI agents 1.60, API 1.36, AI mention 1.17 |
| United Kingdom | Leadership 1.61, communication 1.56, API 1.08, Python 1.01, AI mention 0.94 |
| Germany | LLMs 1.57, communication 1.12, AWS 1.07, Python 1.03, AI mention 0.96 |
| India | only AI mention has enough postings (LQ 0.84); sample too small for the rest |
| Mexico | not enough postings per skill (threshold 10) |

The patterns are plausible but sample-driven: Canada over-indexes on web
front-end skills, the UK on leadership and communication, Germany on LLMs. The
United States is the only country with a large enough sample to compare several
skills reliably.

Mexico cannot be compared at skill level with this posting sample; its
conclusions rely on ENOE and ILOSTAT instead. This is a documented limitation,
not a missing computation.

## 5. Posting demand versus official employment

`mart_role_demand_vs_employment`. `demand_concentration` = posting share /
official employment share in the latest 12 months. Above 1 means the role
attracts more posting demand than its current employment share.

| Role | Official employment | Postings (12m) | Postings per 1,000 workers | Concentration |
| --- | ---: | ---: | ---: | ---: |
| Other computer occupations | 435,370 | 889 | 2.04 | **3.39** |
| Cybersecurity | 190,650 | 214 | 1.12 | 1.86 |
| Data engineering | 137,130 | 142 | 1.04 | 1.72 |
| Software development | 1,850,310 | 1,213 | 0.66 | 1.09 |
| Web and UX design | 113,330 | 61 | 0.54 | 0.89 |
| DevOps and cloud | 494,080 | 227 | 0.46 | 0.76 |
| IT management | 670,570 | 183 | 0.27 | 0.45 |
| QA and testing | 186,740 | 49 | 0.26 | 0.44 |
| Computer research | 37,200 | 7 | 0.19 | 0.31 |
| Data science | 403,700 | 45 | 0.11 | 0.19 |
| IT support | 863,380 | 37 | 0.04 | 0.07 |
| Systems analysis | 519,530 | 0 | 0.00 | 0.00 |

Cybersecurity, data engineering and "other computer" roles post far more than
their employment share, consistent with the BLS growth projections for the
first two. IT support and systems analysis post far less. Data science posts
little relative to its official SOC employment, but that SOC also includes
statisticians and operations research analysts, so it is not a clean
data-scientist measure. Roles without a dedicated SOC (ML/AI engineering 11.3%
of postings, data analysis 2.5%) have no official denominator and are kept out
of the ratio rather than given an invented one.

## 6. Technology readiness and human capital

`mart_country_tech_readiness` combines six latest World Bank indicators into an
equal-weight percentile score (>= 4 components required). It ranks six countries
descriptively; the weights are arbitrary and the sample is six.

| Country | R&D % GDP | Researchers per M | Tertiary % | Internet % | Broadband /100 | High-tech exports % | Score | Rank |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| United Kingdom | 2.68 | 4,473 | 80.4 | 95.5 | 42.2 | 29.2 | **0.767** | 1 |
| United States | 3.45 | 4,937 | 79.4 | 94.7 | 38.9 | 24.3 | 0.733 | 2 |
| Germany | 3.15 | 5,926 | 76.7 | 93.5 | 45.6 | 18.0 | 0.667 | 3 |
| Canada | 1.79 | 5,624 | 76.3 | 94.4 | 42.5 | 16.1 | 0.500 | 4 |
| Mexico | 0.25 | 438 | 48.2 | 83.1 | 21.7 | 19.3 | 0.233 | 5 |
| India | 0.65 | 259 | 34.4 | 70.0 | 3.2 | 18.6 | 0.100 | 6 |

The United States leads on R&D spending but not on the composite: the UK and
Germany score higher on broadband, internet penetration and researcher density.
Mexico's internet access (83%) is close to the leaders while its R&D spending
and researcher density are an order of magnitude lower; its high-tech export
share is similar to Germany's. India combines the lowest broadband and tertiary
enrolment.

These are context indicators for the labour market, not measures of AI impact,
and the ranking of six countries with equal weights should not be over-read.
Full indicator detail, including rank and ratio to the US, is in
`mart_country_indicator_context`.

## 7. Skill intelligence

`mart_skill_cooccurrence`, `mart_skill_salary` and `mart_skill_role_matrix`.

### Skill combinations (lift, >= 20 postings, >= 1% support)

| Pair | Postings | Lift |
| --- | ---: | ---: |
| Azure + Google Cloud | 436 | 5.80 |
| Machine learning + PyTorch | 488 | 4.70 |
| Java + Scala | 439 | 4.37 |
| CI/CD + Git | 962 | 4.27 |
| Machine learning + NLP | 491 | 4.10 |
| Docker + Terraform | 882 | 3.99 |
| AI agents + AI mention | 1,133 | 3.91 |
| Deep learning + Machine learning | 657 | 3.88 |
| Kafka + Kubernetes | 606 | 3.87 |
| LLMs + AI mention | 1,394 | 3.66 |
| Docker + Kubernetes | 1,553 | 3.49 |
| JavaScript + Node.js | 2,715 | 3.45 |

The pairs are coherent technology stacks: cloud multi-provider, Python ML tooling,
JVM data engineering, container orchestration and the modern AI toolchain. The
most frequent pair is React + TypeScript (5,932 postings, lift 2.0), which is
volume rather than surprise.

### Skill and salary associations (>= 50 observations)

| Higher median | USD | Lower median | USD |
| --- | ---: | --- | ---: |
| Deep learning | 242,097 | Test automation | 50,000 |
| PyTorch | 176,500 | Snowflake | 83,600 |
| Apache Spark | 164,749 | Linux | 93,412 |
| AI agents | 155,000 | Azure | 98,753 |
| LLMs | 150,000 | Security engineering | 104,000 |

These are **not returns to learning a skill**. A posting mentions many skills, the
samples overlap, and medians are unadjusted for role, seniority and country. The
low Snowflake and Azure medians, for example, likely reflect European and
non-US postings rather than the value of those skills.

## 8. What changed in the data

- Added **Jobicy** (100 postings) and **Himalayas** (100 postings) as posting
  sources; the catalogue now has **24 sources**.
- Added CES **average hourly earnings** series for Information and computer
  systems design.
- Fixed a currency join fan-out that duplicated USD salary observations. The
  salary fact now has 4,099 rows for 4,099 distinct postings (previously 7,295
  rows). The latest-12-month median salary is $142,023 and the AI-skill salary
  association is +13.2% (previously reported as -0.6%, which was an artifact).
- The total posting panel grew, but the long-history forecasts still use Hacker
  News only for consistency.
