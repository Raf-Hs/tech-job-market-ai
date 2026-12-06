# Job Posting Quality and Representativeness

> Measured on the 2026-12-05 snapshot from `mart_source_quality_scorecard`,
> `mart_posting_duplicates` and `mart_country_source_coverage`.

## 1. Why this exists

Job postings are the only source with current, title-level, skill-level demand.
They are also a non-probability sample: remote-first, English-language,
startup-heavy feeds. This document measures their quality instead of assuming
it, and states what they cannot support.

## 2. Method

### Canonical posting identity

`int_posting_canonical` normalises employer and title:

- lowercase, punctuation removed, whitespace collapsed;
- common legal suffixes removed (`inc`, `llc`, `ltd`, `gmbh`, `ag`, `sa`, `bv`,
  `plc`, `co`, `group`, applied twice to handle "Co, Inc");

The canonical key is `company | title | country | posting month`. The month
component prevents hundreds of genuinely different "Software Engineer" openings
at one employer from collapsing into a single group. The rule is conservative:
reposts in later months are not merged, and unknown-country postings only match
other unknown-country postings.

### Source scorecard

Every component is measured, and `quality_score` is a weighted percentile
composite across sources (weights in `dbt_project.yml`): country coverage 30%,
salary disclosure 20%, skill richness 15%, role diversity 15%, freshness 10%,
uniqueness 10%. It is a **relative ranking among the collected sources**, not an
absolute quality or representativeness measure.

## 3. Results

### Source scorecard

| Rank | Source | Postings | Tech share | Country identified | Salary disclosed | Skills/posting | Duplicate share | Score |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Remote OK | 100 | 34.0% | 72.0% | 41.2% | 4.4 | 3.0% | 0.63 |
| 2 | Jobicy | 100 | 39.0% | 70.0% | 41.0% | 5.1 | 4.0% | 0.57 |
| 3 | Remotive | 15 | 40.0% | 66.7% | 50.0% | 5.9 | 13.3% | 0.53 |
| 4 | Himalayas | 100 | 25.0% | 64.0% | 44.0% | 2.8 | 2.0% | 0.39 |
| 5 | Hacker News | 48,672 | 79.2% | 42.4% | 10.1% | 3.1 | 0.6% | 0.34 |
| 6 | Arbeitnow | 2,319 | 37.6% | 34.9% | 18.0% | 3.2 | 7.3% | 0.24 |

Hacker News supplies **94.9%** of all postings and the best tech share and role
diversity, but it has the lowest salary disclosure (10.1%) and weak country
identification (42.4%). Arbeitnow, despite structured API fields, has the lowest
country identification and the highest duplicate share. Small feeds (100
postings) dominate the top ranks because the score rewards diversity per
posting, not volume; a rank difference of a few tenths among 15-100 posting
sources is not meaningful.

### Cross-source duplicates

| Kind | Groups | Postings |
| --- | ---: | ---: |
| Cross-source | 4 | 8 |
| Within source | 223 | 487 |

The four cross-source groups are ClickHouse (account executive, solutions
architect), Temporal Technologies (sales director) and Luxury Presence (staff
product designer), each appearing in two feeds. The very low cross-source
overlap means the feeds are largely complementary rather than redundant; it
also means de-duplication does not materially change the panel.

Within-source duplicates are mostly Arbeitnow reposts (7.3% of its postings).

### Country coverage by source

| Country | Postings | Hacker News share |
| --- | ---: | ---: |
| Unknown/global (XX) | 29,634 | 94.6% |
| United States | 14,278 | 98.8% |
| United Kingdom | 3,211 | 90.0% |
| Germany | 2,168 | 76.3% |
| Canada | 1,360 | 99.3% |
| India | 572 | 98.9% |
| Mexico | 83 | 92.8% |

Every country is dominated by one source. Country comparisons therefore compare
**Hacker News sub-samples**, not independent market samples. Mexico has 83
postings in total, far too few for posting-based conclusions.

## 4. What was improved

- Canonical employer/title identity with an explicit, documented matching rule.
- Cross-source and within-source duplicate measurement.
- Per-source scorecard with measured coverage, disclosure, richness, freshness
  and duplication.
- Country x source coverage, making source dominance visible.
- Referential-integrity tests (`posting_skills.skill_id` to the skill seed,
  posting source to the catalog) and a unique posting-id test.
- Dashboard section for source quality, duplicates and coverage.

## 5. What could not be measured

- **Posting expiration**: the feeds do not expose a reliable expiry field in the
  stored records, so time-to-fill and active-posting counts are unknown.
- **Employer identity**: names are normalised but there is no employer registry,
  so subsidiaries and rebrands remain separate.
- **Seniority, experience and education**: not consistently structured.
- **Sampling frame**: none of the sources publishes one, so no design weights
  can be computed.
- **Remote classification** is text-based ("remote", "anywhere", ...) and does
  not distinguish hybrid from on-site when the text is silent.
- **Skill extraction** is a curated regex taxonomy: consistent by construction,
  but it measures mentions, not proficiency, and misses synonyms outside the
  taxonomy.
- **Salary** is available only when disclosed, and disclosure is selective.

## 6. Conclusion

The posting panel is usable for **relative demand and skill-mix** questions, and
for **within-source time trends**. It is not representative of the labour
market, it cannot estimate absolute hiring volumes, and cross-country posting
comparisons largely reflect Hacker News. Official statistics (BLS, ENOE,
ILOSTAT) remain the basis for employment and wage levels; postings add current
role and skill signals.

## 7. Reproduce

```bash
dbt build --select mart_source_quality_scorecard mart_posting_duplicates mart_country_source_coverage
```
