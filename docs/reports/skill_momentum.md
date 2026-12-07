# Source-adjusted skill momentum

> Generated 2026-12-07 11:47 UTC from `data/warehouse/tech_jobs.duckdb`.
> Reproduce: `python scripts/analytics.py --finding skill_momentum`.

## Question

Which skills gained or lost penetration without a change in source mix?

## Metric definition

penetration = postings mentioning the skill / tech postings that year, on one source. yoy_change compares with the previous year; change_3y with three years earlier (>= 10 postings at the base). is_reliable requires >= 30 postings.

## Source datasets

Bronze: Hacker News Who is Hiring postings.

## Transformation models

stg_postings, stg_posting_skills, dim_skill, mart_skill_momentum

## Filters

Hacker News, technology postings, reliable skill-years only in the report ordering.

## Observation period

2019-2026, latest year shown.

## Methodology

Single-source restriction holds source composition constant. Distinct postings, not mentions.

## Results

| skill_name | postings_with_skill | penetration | prior_penetration | yoy_change | change_3y | trend_label |
| --- | --- | --- | --- | --- | --- | --- |
| Model evaluation | 126 | 0.0488 | 0.019 | 1.5684 | 13.3529 | Rising |
| Scala | 36 | 0.014 | 0.0071 | 0.9718 | 1.0588 | Rising |
| Retrieval-augmented generation | 74 | 0.0287 | 0.0152 | 0.8882 | nan | Rising |
| Excel | 53 | 0.0205 | 0.0109 | 0.8807 | 0.6532 | Rising |
| AI agents | 391 | 0.1516 | 0.0861 | 0.7607 | 34.2558 | Rising |
| Statistics | 30 | 0.0116 | 0.0068 | 0.7059 | 2.4118 | Rising |
| Experimentation and A/B testing | 37 | 0.0143 | 0.0084 | 0.7024 | 1.3065 | Rising |
| Snowflake | 54 | 0.0209 | 0.0131 | 0.5954 | 0.6855 | Rising |
| Data modeling | 48 | 0.0186 | 0.0127 | 0.4646 | 1 | Rising |
| dbt | 33 | 0.0128 | 0.0093 | 0.3763 | 0.5422 | Rising |
| Rust | 245 | 0.095 | 0.0705 | 0.3475 | 0.7086 | Rising |
| Linux and Unix | 149 | 0.0578 | 0.0429 | 0.3473 | 0.0865 | Rising |
| MongoDB | 60 | 0.0233 | 0.0174 | 0.3391 | -0.0332 | Rising |
| CI and CD | 157 | 0.0609 | 0.046 | 0.3239 | 0.3872 | Rising |
| PostgreSQL | 528 | 0.2047 | 0.1675 | 0.2221 | 0.5085 | Rising |
| AI mention (generic) | 1441 | 0.5585 | 0.4574 | 0.221 | 1.9379 | Rising |
| Leadership and mentoring | 172 | 0.0667 | 0.0547 | 0.2194 | 0.8579 | Rising |
| Data warehouse and lakehouse | 41 | 0.0159 | 0.0134 | 0.1866 | 0.4324 | Stable |
| Security engineering | 81 | 0.0314 | 0.0267 | 0.176 | 0.1418 | Stable |
| Computer vision | 66 | 0.0256 | 0.0221 | 0.1584 | -0.0154 | Stable |
| Git and version control | 312 | 0.1209 | 0.105 | 0.1514 | 0.167 | Stable |
| SQL | 126 | 0.0488 | 0.0426 | 0.1455 | 0.1349 | Stable |
| ETL and data pipelines | 155 | 0.0601 | 0.0525 | 0.1448 | 1.3385 | Stable |
| Product and strategy | 32 | 0.0124 | 0.0109 | 0.1376 | 0.6757 | Stable |
| PyTorch | 71 | 0.0275 | 0.0242 | 0.1364 | 1.1654 | Stable |
| APIs and microservices | 485 | 0.188 | 0.1675 | 0.1224 | 0.3603 | Stable |
| LLMs and language models | 367 | 0.1422 | 0.1287 | 0.1049 | 2.0846 | Stable |
| Communication and stakeholders | 224 | 0.0868 | 0.0789 | 0.1001 | 0.0395 | Stable |
| JavaScript | 446 | 0.1729 | 0.1576 | 0.0971 | 0.1235 | Stable |
| Docker | 177 | 0.0686 | 0.0628 | 0.0924 | 0.2405 | Stable |
| Python | 731 | 0.2833 | 0.2601 | 0.0892 | 0.2122 | Stable |
| Node.js | 181 | 0.0702 | 0.0649 | 0.0817 | 0.4936 | Stable |
| Terraform | 169 | 0.0655 | 0.0609 | 0.0755 | 0.4719 | Stable |
| TypeScript | 670 | 0.2597 | 0.2439 | 0.0648 | 0.4145 | Stable |
| Vector databases | 30 | 0.0116 | 0.0109 | 0.0642 | 1.3673 | Stable |
| Java | 102 | 0.0395 | 0.0376 | 0.0505 | -0.3417 | Stable |
| C and C++ | 193 | 0.0748 | 0.0715 | 0.0462 | -0.2241 | Stable |
| Kubernetes | 279 | 0.1081 | 0.1035 | 0.0444 | 0.1537 | Stable |
| Microsoft Azure | 77 | 0.0298 | 0.0286 | 0.042 | 0.9226 | Stable |
| Deep learning | 35 | 0.0136 | 0.0134 | 0.0149 | -0.4625 | Stable |
| AWS | 448 | 0.1736 | 0.1728 | 0.0046 | 0.24 | Stable |
| React | 661 | 0.2562 | 0.2561 | 0.0004 | 0.0574 | Stable |
| Django | 71 | 0.0275 | 0.0292 | -0.0582 | -0.3862 | Stable |
| Machine learning | 395 | 0.1531 | 0.1638 | -0.0653 | -0.1094 | Stable |
| Apache Kafka | 41 | 0.0159 | 0.0171 | -0.0702 | 0.0063 | Stable |
| Test automation | 34 | 0.0132 | 0.0146 | -0.0959 | -0.2865 | Stable |
| Google Cloud | 157 | 0.0609 | 0.0715 | -0.1483 | 0.4818 | Stable |
| FastAPI | 76 | 0.0295 | 0.036 | -0.1806 | 1.5214 | Stable |
| Generative AI | 52 | 0.0202 | 0.0273 | -0.2601 | 0.3931 | Declining |
| Go | 37 | 0.0143 | 0.0301 | -0.5249 | -0.6266 | Declining |

**Rows returned:** 50

## Limitations

Mentions are not proficiency. HN is self-selected. Percentage changes from small bases are volatile.

## Reproduction command

```bash
python scripts/analytics.py --finding skill_momentum
```
