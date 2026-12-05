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

## 5. What changed in the data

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
