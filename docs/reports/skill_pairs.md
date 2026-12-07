# Skill combinations in the latest year

> Generated 2026-12-07 11:47 UTC from `data/warehouse/tech_jobs.duckdb`.
> Reproduce: `python scripts/analytics.py --finding skill_pairs`.

## Question

Which skills appear together more than independence would predict?

## Metric definition

support = pair postings / tech postings; lift = support / (share A * share B). Minimum 20 co-occurring postings.

## Source datasets

Bronze: Hacker News Who is Hiring postings.

## Transformation models

stg_postings, stg_posting_skills, dim_skill, mart_skill_pair_trends

## Filters

Single source, unordered pairs, >= 20 co-occurring postings.

## Observation period

Latest year in the mart.

## Methodology

Co-occurrence within distinct postings; lift compares with independence.

## Results

| skill_a_name | skill_b_name | n_pairs | support | lift | is_ai_pair |
| --- | --- | --- | --- | --- | --- |
| PyTorch | TensorFlow | 23 | 0.0099 | 31.247 | True |
| Model evaluation | Retrieval-augmented generation | 36 | 0.0156 | 8.938 | True |
| Data warehouse and lakehouse | ETL and data pipelines | 21 | 0.0091 | 7.65 | False |
| Microsoft Azure | Google Cloud | 36 | 0.0156 | 6.894 | False |
| Machine learning | TensorFlow | 22 | 0.0095 | 5.372 | True |
| JavaScript | Node.js | 173 | 0.0747 | 4.961 | False |
| Machine learning | PyTorch | 60 | 0.0259 | 4.953 | True |
| LLMs and language models | Retrieval-augmented generation | 57 | 0.0246 | 4.859 | True |
| Apache Kafka | Kubernetes | 24 | 0.0104 | 4.857 | False |
| MongoDB | Node.js | 22 | 0.0095 | 4.69 | False |
| Kubernetes | Terraform | 95 | 0.041 | 4.664 | False |
| Machine learning | Product and strategy | 25 | 0.0108 | 4.579 | True |
| Deep learning | Machine learning | 27 | 0.0117 | 4.521 | True |
| Docker | Terraform | 56 | 0.0242 | 4.334 | False |
| ETL and data pipelines | SQL | 35 | 0.0151 | 4.149 | False |
| CI and CD | Docker | 49 | 0.0212 | 4.082 | False |
| Microsoft Azure | CI and CD | 21 | 0.0091 | 4.021 | False |
| LLMs and language models | Model evaluation | 77 | 0.0333 | 3.855 | True |
| CI and CD | Terraform | 44 | 0.019 | 3.839 | False |
| CI and CD | Git and version control | 81 | 0.035 | 3.828 | False |
| AWS | Terraform | 122 | 0.0527 | 3.73 | False |
| Generative AI | Machine learning | 33 | 0.0143 | 3.719 | True |
| C and C++ | Linux and Unix | 45 | 0.0194 | 3.623 | False |
| Microsoft Azure | Terraform | 20 | 0.0086 | 3.558 | False |
| Computer vision | Machine learning | 40 | 0.0173 | 3.552 | True |

**Rows returned:** 25

## Limitations

Association, not causation. Mentions are not proficiency. Small counts inflate lift.

## Reproduction command

```bash
python scripts/analytics.py --finding skill_pairs
```
