# Skills Intelligence

> Computed on the 2026-12-07 warehouse snapshot from `mart_skill_momentum`,
> `mart_skill_pair_trends` and `mart_skill_role_shift`.

## 1. Why a separate layer

Skill counts are easy to misread. A skill can "grow" because a new source was
added, because the same posting mentions it five times, or because a handful of
postings use it. This layer addresses the first two problems:

- **Single source.** All trends use one posting source with long history
  (`skills_trend_source`, default Hacker News). Source composition is therefore
  constant by construction.
- **Distinct postings.** A posting counts once per skill, never once per mention.
- **Minimum samples.** Pair trends require at least 20 co-occurring postings;
  3-year skill changes require at least 10 postings three years earlier;
  `is_reliable` marks at least 30 postings in the year.
- **Mentions are not proficiency.** A posting that lists Python says the
  employer asked for it, not that the candidate is proficient.

These are still observations from a self-selected source. They describe the
Hacker News hiring text, not the labour market.

## 2. Skill momentum (2025 vs 2024, reliable skills)

Penetration = postings mentioning the skill / tech postings that year.

| Rising skill | Penetration 2024 | 2025 | Change |
| --- | ---: | ---: | ---: |
| AI agents | 1.5% | 8.6% | **+478%** |
| BigQuery | 0.4% | 1.3% | +253% |
| Model evaluation | 0.7% | 1.9% | +179% |
| FastAPI | 1.4% | 3.6% | +165% |
| NLP | 0.6% | 1.2% | +98% |
| Vector databases | 0.6% | 1.1% | +88% |
| Google Cloud | 4.4% | 7.2% | +63% |
| Leadership and mentoring | 3.5% | 5.5% | +57% |
| Docker | 4.1% | 6.3% | +52% |
| AI mention (generic) | 30.2% | 45.7% | +52% |

| Declining skill | Penetration 2024 | 2025 | Change |
| --- | ---: | ---: | ---: |
| Snowflake | 1.9% | 1.3% | -32% |
| Deep learning | 1.8% | 1.3% | -26% |
| Java | 4.9% | 3.8% | -23% |
| Apache Spark | 1.3% | 1.1% | -20% |
| Django | 3.6% | 2.9% | -19% |
| Data warehouse and lakehouse | 1.6% | 1.3% | -15% |
| C and C++ | 8.3% | 7.2% | -14% |
| Computer vision | 2.6% | 2.2% | -13% |
| Go | 3.4% | 3.0% | -11% |
| Generative AI | 3.0% | 2.7% | -10% |

**Reading.** The rise is concentrated in the AI toolchain (agents, evaluation,
vector databases, NLP) and in cloud/container tooling. The declines are older
general-purpose stacks and, notably, deep learning and generative AI mentions,
which may reflect terminology consolidation into the generic "AI" label rather
than abandonment. Percentage changes from small bases are volatile; the
`is_reliable` flag and the underlying counts matter more than the ranking.

## 3. Skill combinations (2025)

Top pairs by lift (support >= 20 postings):

| Pair | Postings | Lift |
| --- | ---: | ---: |
| BigQuery + Google Cloud | 30 | 9.05 |
| Azure + Google Cloud | 42 | 5.64 |
| Kubernetes + Terraform | 111 | 4.84 |
| CI/CD + Git | 85 | 4.83 |
| JavaScript + Node.js | 179 | 4.80 |
| AI agents + RAG | 22 | 4.61 |
| CI/CD + Docker | 44 | 4.18 |
| Docker + Kubernetes | 96 | 4.06 |
| Machine learning + PyTorch | 57 | 3.94 |
| Kafka + Kubernetes | 25 | 3.88 |

Lift > 1 means the pair appears together more than independence predicts. The
pairs describe coherent stacks (cloud multi-provider, container orchestration,
JVM data plumbing, the AI agent stack), not causal complementarity.

The highest-volume AI pairs in 2025 are generic AI + machine learning (383),
generic AI + LLMs (369), AI agents + generic AI (262), LLMs + machine learning
(137) and AI agents + LLMs (90). The agent/LLM/RAG cluster is now a recognisable
stack rather than isolated keywords.

## 4. Skill-role shifts (2025 vs 2022)

Role share = postings of a role mentioning the skill / all postings mentioning
the skill that year. A drop means the skill spread to other roles.

| Skill | Role | Share 2022 | 2025 | Change |
| --- | --- | ---: | ---: | ---: |
| Generative AI | ML and AI engineering | 85.7% | 27.3% | **-58.4 pp** |
| Prompt engineering | Software development | 100% | 47.1% | -52.9 pp |
| Tableau | Data engineering | 53.8% | 11.1% | -42.7 pp |
| Deep learning | Other computer occupations | 3.6% | 44.2% | **+40.6 pp** |
| Databricks | ML and AI engineering | 19.0% | 50.0% | +31.0 pp |
| Tableau | Software development | 36.4% | 66.7% | +30.3 pp |
| Deep learning | ML and AI engineering | 72.1% | 41.9% | -30.3 pp |
| scikit-learn | Other computer occupations | 3.3% | 33.3% | +30.0 pp |
| Looker | Data and business analysis | 20.0% | 50.0% | +30.0 pp |
| Test automation | Software development | 48.3% | 19.2% | -29.1 pp |

**Reading.** AI skills are diffusing out of the ML/AI engineering role into
software development and other computer occupations. That is consistent with AI
tooling becoming part of general engineering rather than a specialist niche.
Absolute shares for rare skills are based on few postings, so individual rows
should be treated as illustrative.

## 5. What this does not show

- It does not show that a skill is growing in the whole labour market: it is one
  source.
- It does not measure proficiency, quality or hiring outcomes.
- It does not establish that a skill causes higher pay or employment.
- It does not separate a genuine change in employer demand from a change in how
  Hacker News commenters write about the same demand.

## 6. Reproduce

```bash
python -m dbt.cli.main build --project-dir dbt_project --profiles-dir dbt_project \
    --select mart_skill_momentum mart_skill_pair_trends mart_skill_role_shift
```
