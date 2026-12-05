# The State of the Technology Job Market: How Artificial Intelligence Is Reshaping Technology Careers

**Data snapshot:** 2026-12-04 · **Markets:** United States and Mexico in depth; Canada, United Kingdom, Germany and India for comparison · **Author:** tech-job-market-ai platform

> **Reading guide.** Every statement is labelled by evidence type:
> **[Historical]** official statistics on what happened;
> **[Current]** the latest official or posting observation;
> **[Projection]** a model-based BLS scenario, not a forecast;
> **[Research estimate]** an academic exposure measure, not a market outcome.
> Figures are reproducible from `data/warehouse/tech_jobs.duckdb`.

---

## Executive summary

1. **The technology industry is smaller than its 2022 peak, not in free fall.**
   US Information-sector employment fell from **3,115 thousand in November 2022
   to 2,739 thousand in November 2026**, a decline of **12.1%** from peak, while
   remaining roughly flat versus 2015. **[Historical/Current]**

2. **Technology occupations remain a large, well-paid core of the US labour
   market.** OEWS 2025 measures **5.90 million** workers in technology SOCs with a
   dedicated role, earning a median of roughly **$105,000-$175,000** depending on
   role, against **155.5 million** total US employment (3.8%). **[Current]**

3. **AI exposure is high everywhere in technology; the differentiator is
   whether AI automates or augments the work.** Median role exposure is **0.917**
   on a 0-1 index. Automation and augmentation correlate **-0.64** across roles:
   QA/testing, data engineering and software development lean automation;
   IT management, systems analysis and data science lean augmentation.
   **[Research estimate]**

4. **Demand is rotating, not collapsing.** In the collected posting panel,
   software development postings fell **12.7%** year over year while data
   engineering rose **28.9%**, IT management **27.3%** and QA **123.8%** from a
   small base. ML/AI engineering is the second-largest technology posting category
   despite a **6.8%** dip. **[Current observation, biased sample]**

5. **AI skills are becoming table stakes and are associated with higher pay.**
   The share of distinct technology postings mentioning at least one AI skill
   rose from **38.8% (2024)** to **53.0% (2025)**. Python, LLMs, cloud and
   data-pipeline skills grew faster than the overall posting base, while Java,
   Django and C/C++ mentions declined. Postings that mention an AI skill have a
   **13.2% higher** median explicit salary, but this is an association:
   AI-skill postings skew toward the US, seniority and specific roles.
   **[Current observation]**

6. **BLS projects solid growth for most technology roles through 2035**:
   +26.5% for data science, +21.0% for cybersecurity and +8.9% for software
   development, with IT support the clear exception at **-2.7%**.
   **[Projection]**

---

## 1. Current state of the technology industry

### Historical evidence

The Information sector (CES series `CES5000000001`) is the best available
official proxy for the technology industry. It employed **2,740 thousand** people
in January 2015 and **2,739 thousand** in November 2026 -- essentially unchanged
over eleven years. But the path matters: employment peaked at **3,115 thousand**
in November 2022 and has declined in most months since. The 2020 pandemic shock
was recovered by late 2021; the post-2022 correction was not.

This is a sector-level aggregate, and "Information" includes publishing,
telecommunications and media as well as software. It understates pure technology
hiring in other sectors (finance, healthcare, manufacturing) and overstates the
industry's dependence on software. It is context, not a technology-occupation
measure.

### Current observations

- **Information-sector employment:** 2,739 thousand (November 2026, CES).
- **Information-sector openings and hires:** 81 thousand openings and 106
  thousand hires in October 2026 (JOLTS). Openings are below hires, which is
  unusual for an expanding sector and consistent with a cautious hiring market.
- **Technology employment:** 5.90 million across measured technology SOCs
  (OEWS 2025), of which software development is 1.85 million, IT support 0.86
  million, IT management 0.67 million and systems analysis 0.52 million.
- **Posting panel:** 39,440 distinct technology postings across 2019-2026 from
  four public sources, with 3,491 in the latest 12 months.

The current picture is therefore **a large, high-wage, slow-growing sector** that
is reallocating headcount across roles rather than expanding uniformly.

---

## 2. How AI exposure is measured here

Two independent research measures are combined:

- **Eloundou et al. (2023)** GPT exposure: `beta` (direct, E1) and `gamma`
  (overall). Complementary exposure is `E2 = gamma - beta`.
- **Felten et al. (2021)** AI Occupational Exposure (AIOE), as a percentile.

They are blended with O*NET task features into three bounded indices:

```
overall exposure = 0.65 * Eloundou gamma + 0.35 * AIOE percentile
automation       = 0.55 * percentile(E1) + 0.45 * routine_intensity
augmentation     = 0.55 * percentile(E2) + 0.45 * cognitive_profile
```

**What they mean:** relative exposure to AI capabilities, and the task
orientation toward replacement versus support. **What they do not mean:** the
probability that a job disappears. Exposure is not displacement, and neither
index measures actual employment change.

---

## 3. Most AI-exposed occupations

**[Research estimate]** Blended exposure by technology role (0-1):

| Rank | Role | Exposure | Automation | Augmentation | Human judgment | BLS 2025-35 projection |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Web and UX design | 1.00 | 0.67 | 0.64 | 0.60 | +6.1% |
| 2 | Data science ML and statistics | 0.99 | 0.67 | 0.73 | 0.60 | +26.5% |
| 3 | QA and software testing | 0.95 | 0.74 | 0.50 | 0.54 | +5.7% |
| 4 | Other computer occupations | 0.94 | 0.72 | 0.65 | 0.60 | +5.1% |
| 5 | Data and business analysis | 0.93 | 0.69 | 0.72 | 0.63 | no dedicated SOC |
| 6 | ML and AI engineering | 0.92 | 0.69 | 0.70 | 0.59 | no dedicated SOC |
| 7 | Cybersecurity | 0.92 | 0.67 | 0.68 | 0.56 | +21.0% |
| 8 | Data engineering | 0.92 | 0.71 | 0.52 | 0.59 | +4.4% |
| 9 | Software development | 0.91 | 0.70 | 0.49 | 0.56 | +8.9% |
| 10 | Systems analysis | 0.90 | 0.69 | 0.73 | 0.65 | +7.9% |
| 11 | IT management | 0.88 | 0.65 | 0.81 | 0.65 | +15.8% |
| 12 | Computer research | 0.86 | 0.65 | 0.66 | 0.62 | +21.8% |
| 13 | DevOps cloud | 0.83 | 0.69 | 0.62 | 0.61 | +0.2% |
| 14 | IT and network support | 0.72 | 0.67 | 0.56 | 0.58 | -2.7% |

Three patterns stand out:

- **The spread is narrow.** Every technology role is between 0.72 and 1.00. AI
  exposure is a characteristic of knowledge work broadly, not a differentiator
  *between* technology roles. The differentiator is the automation/augmentation
  mix.
- **QA and software development are the most automation-leaning** among large
  roles (0.74 and 0.70), with comparatively low augmentation (0.50 and 0.49).
  These are the roles where routine code generation, test generation and
  triage map most directly onto existing tasks.
- **IT support has the lowest exposure but the worst demand outlook.** Low
  exposure is not resilience if demand is shrinking.

The highest-exposure roles are also the ones with the smallest employment bases
in some cases (web design 113 thousand, data science 404 thousand), so a high
index affects fewer workers than the same index applied to software development.

---

## 4. Most resilient occupations

"Resilience" is not a single official statistic. Here it is defined as the
combination of **high augmentation relative to automation**, **high human
judgment**, and **positive projected demand**. On that definition:

| Role | Augmentation | Automation | Human judgment | BLS projection | Assessment |
| --- | --- | --- | --- | --- | --- |
| IT management | 0.81 | 0.65 | 0.65 | +15.8% | Strongest augmentation profile; strategy and people work |
| Systems analysis | 0.73 | 0.69 | 0.65 | +7.9% | High judgment, moderate growth |
| Data science | 0.73 | 0.67 | 0.60 | +26.5% | Highest projected growth; augmentation-heavy |
| Data and business analysis | 0.72 | 0.69 | 0.63 | no SOC | Augmentation-heavy; demand measured from postings |
| ML and AI engineering | 0.70 | 0.69 | 0.59 | no SOC | Builds the technology driving the change |
| Cybersecurity | 0.68 | 0.67 | 0.56 | +21.0% | Strong growth; trust and adversarial judgment resist automation |

**Cybersecurity** deserves special note: it combines the second-highest
projected growth (+21.0%) with a balanced exposure profile. As AI increases the
volume and sophistication of attacks, security work is likely to expand even as
parts of it are automated.

**IT support** is the counter-example: low exposure (0.72) but a projected
**-2.7%** decline and only 34 postings in the latest 12 months. Low AI exposure
does not protect a role whose demand is falling for other reasons (automation of
support tickets, cloud outsourcing, offshoring).

---

## 5. Fast-growing technology roles

**[Projection]** BLS 2025-2035, summed over primary SOCs:

| Role | 2025 employment | 2035 projection | Change | Annual openings |
| --- | --- | --- | --- | --- |
| Data science ML and statistics | 403,700 | 536,500 | **+26.5%** | 34.4k |
| Computer and information research | 37,200 | 47,000 | **+21.8%** | 2.9k |
| Cybersecurity | 190,650 | 233,400 | **+21.0%** | 14.1k |
| IT management | 670,570 | 793,900 | **+15.8%** | 53.5k |
| Software development | 1,850,310 | 2,085,900 | **+8.9%** | 105.0k |
| Systems analysis | 519,530 | 587,200 | +7.9% | 32.9k |
| Web and UX design | 113,330 | 140,800 | +6.1% | 8.3k |
| QA and testing | 186,740 | 198,200 | +5.7% | 10.7k |
| Other computer occupations | 435,370 | 495,300 | +5.1% | 27.0k |
| Data engineering | 137,130 | 150,900 | +4.4% | 7.2k |
| DevOps cloud | 494,080 | 506,200 | +0.2% | 23.0k |
| IT support | 863,380 | 878,800 | **-2.7%** | 48.7k |

**[Current observation]** The posting panel tells a different but compatible
story. Software development still dominates volume (1,205 postings in 12
months), followed by other computer occupations (863), ML/AI engineering (398),
DevOps (224), cybersecurity (210) and IT management (182). Data engineering (134)
is smaller but growing fastest among data roles.

**Openings versus growth:** IT support has the second-largest annual openings
count (48.7k) despite shrinking employment. Openings include replacement demand,
so a declining occupation can still hire heavily. Growth and opportunity are not
the same measure.

---

## 6. Declining or transforming roles

- **IT support:** the only technology role with a negative projection (-2.7%)
  and the lowest exposure. Transforming toward cloud support and automation of
  tier-1 tickets. **[Projection]**
- **Software development:** 1.85 million workers, +8.9% projected, but the
  largest posting decline in the panel (-12.7% year over year) and an
  automation-leaning exposure profile (0.70 vs 0.49 augmentation). The role is
  not disappearing; the *junior, routine* portion of it is most exposed.
  **[Current + Research estimate]**
- **QA and testing:** highest automation index (0.74) and lowest augmentation
  among large roles (0.50). Postings grew 124% from a small base (47 vs 21), which
  is more consistent with a shift toward test automation and quality engineering
  than with expansion of manual testing. **[Research estimate + Current]**
- **Web and UX design:** highest blended exposure (1.00) with moderate growth
  (+6.1%). Generative design tools compress routine production while raising the
  value of research, judgment and product sense.
- **Data entry (contrast group, non-technology):** included deliberately as an
  automation benchmark. Exposure 0.81, automation 0.77, augmentation 0.40 -- the
  profile most consistent with substitution, though it is a small and declining
  occupation.
- **DevOps cloud:** flat projection (+0.2%) but solid posting volume and a
  balanced profile. The role is transforming toward platform engineering rather
  than shrinking.

---

## 7. Skills gaining market value

**[Current observation]** Skill mentions in technology postings, 2025 vs 2024
(minimum 100 mentions in 2024), counted per distinct posting:

| Skill | 2024 | 2025 | Change |
| --- | --- | --- | --- |
| Google Cloud | 136 | 230 | **+69%** |
| Leadership and mentoring | 108 | 176 | **+63%** |
| Docker | 128 | 202 | **+58%** |
| AI mention (generic) | 935 | 1,472 | **+57%** |
| LLMs and language models | 275 | 414 | **+51%** |
| ETL and data pipelines | 118 | 169 | **+43%** |
| Node.js | 151 | 209 | **+38%** |
| PostgreSQL | 404 | 539 | **+33%** |
| CI and CD | 113 | 148 | **+31%** |
| TypeScript | 604 | 785 | **+30%** |
| APIs and microservices | 419 | 539 | **+29%** |
| Terraform | 153 | 196 | **+28%** |
| AWS | 445 | 556 | **+25%** |
| Rust | 185 | 227 | **+23%** |
| Kubernetes | 274 | 333 | **+22%** |
| Python | 695 | 837 | **+20%** |
| SQL | 120 | 137 | +14% |
| React | 726 | 824 | +14% |
| Machine learning | 502 | 527 | +5% |
| Go | 105 | 97 | -8% |
| C and C++ | 257 | 230 | **-11%** |
| Django | 112 | 94 | -16% |
| Java | 152 | 121 | **-20%** |

**Interpretation.** The growth is concentrated in four clusters: **AI/LLM
skills**, **cloud and infrastructure-as-code** (GCP, AWS, Docker, Terraform,
Kubernetes, CI/CD), **data plumbing** (ETL, PostgreSQL, pipelines) and
**leadership/communication**. The declining mentions are older web and
general-purpose stacks (Java, Django, C/C++), not evidence that these languages
are dying -- they remain huge in absolute terms and in non-startup employers.

**Caution:** postings mention what employers write, not what they ultimately
hire for. The panel over-represents startups and remote-first companies. A 20%
increase in Python mentions is a signal about *employer language*, not proof of
a 20% increase in Python jobs.

---

## 8. Salary and hiring trends

**[Current observation]** Explicit salaries only (about 10% of technology
postings disclose pay), converted to USD at official exchange rates, with
implausible values excluded:

| Role | Observations (all years) | Median explicit salary (USD) |
| --- | --- | --- |
| Other computer occupations | 586 | 132,915 |
| Cybersecurity | 199 | 131,670 |
| IT management | 160 | 129,270 |
| ML and AI engineering | 364 | 128,960 |
| IT support | 23 | 125,500 |
| Data science | 50 | 125,000 |
| Software development | 1,681 | 125,000 |
| Data engineering | 174 | 125,000 |
| DevOps cloud | 265 | 110,000 |
| Web and UX design | 73 | 104,000 |
| QA and testing | 24 | 79,675 |
| Data and business analysis | 100 | 61,200 |

The overall median in the latest 12 months is **$142,023**. The data-analysis
median is pulled down by a large share of non-US postings in that role; it
illustrates how much country and source mix matter, and why role medians should
be read together with their sample sizes.

- **AI skills are associated with higher pay, not proven to cause it:** median
  salary for postings mentioning an AI skill is **13.2% higher** than for those
  that do not. Seniority, company and role mix confound this, so it is not a
  causal premium.
- **Official wages are higher than posting salaries** for several roles because
  OEWS covers all workers (including senior and management) while postings skew
  junior and startup. The two are not directly comparable.
- **Salary disclosure is a selection effect.** Roles and companies that disclose
  pay differ systematically from those that do not.

**Hiring:** the Information sector had 81 thousand openings and 106 thousand
hires in October 2026 (JOLTS). Layoffs and discharges remain part of the picture;
the sector is churning, not frozen.

---

## 9. United States vs Mexico

| Measure | United States | Mexico |
| --- | --- | --- |
| Technology employment | 5.90 million (OEWS 2025) | **558,414** (ENOE 2026 Q2, mapped SINCO) |
| Share of total employment | 3.8% of 155.5 million | ~1.1% of ~50.5 million |
| Software development employment | 1.85 million | 370,581 |
| Software median income | $132,562/year (OEWS) | 36,000 MXN/month (~$22,456/year) |
| **Software wage ratio** | **5.9x** | 1x |
| IT support wage ratio | 3.2x | 1x |
| IT management wage ratio | 3.6x | 1x |
| AI exposure (posting-weighted) | 0.916 (1,025 postings) | 0.914 (2 postings; not interpretable) |
| Professional employment share (ILOSTAT) | 23.0% | 10.3% |

**[Historical/Current]** Three observations:

1. **Scale gap, not exposure gap.** Mexico has roughly one-fifth of US software
   employment in the mapped codes. Its posting-weighted AI exposure looks similar,
   but with only two identifiable Mexican postings that comparison is not
   reliable. AI capability is global; labour-market absorption is local.
2. **Wage gap is large but not uniform.** Software shows the widest ratio
   (5.9x), IT support the narrowest (3.2x). These are nominal medians for broad
   groups, unadjusted for cost of living or purchasing power. Mexico's GDP per
   capita is about 15% of the US level (World Bank 2025), so the wage gap is
   smaller in PPP terms but still substantial.
3. **Data limits are serious.** Mexico's SINCO groups software developers and
   analysts together; only 2 identifiable Mexican tech postings appeared in the
   last 12 months; and ENOE income is self-reported. The direction is credible,
   the precise ratios are not.

---

## 10. Three-to-five-year outlook

**[Projection]** BLS 2025-2035 is an eight-to-ten-year horizon; the next 3-5 years
fall inside it. Summed over measured technology roles: **6.15 million (2025) to
6.65 million (2035)**, +8.3%, with **367.7 thousand annual openings**.

| Scenario | Drivers | Likely role winners | Likely role losers |
| --- | --- | --- | --- |
| **Augmentation-led (base)** | AI raises output per worker; firms hire for judgment and system design | Data science, cybersecurity, IT management, systems analysis, ML/AI | Routine QA, tier-1 support, junior web production |
| **Automation-led** | Agents absorb whole workflows; hiring lags output | Platform/MLOps, security, AI governance | Software junior roles, QA, data entry, support |
| **Diffusion-constrained** | Regulation, trust and integration costs slow adoption | All roles grow near BLS projections | Fewer declines; support still shrinks |

The evidence in this snapshot is most consistent with the **augmentation-led**
scenario for high-judgment roles and the **automation-led** scenario for
routine-heavy ones -- simultaneously, not as a single economy-wide outcome.

**What to watch over 3-5 years:** (1) whether software posting declines turn
into OEWS employment declines; (2) whether AI skill mentions keep rising without
a salary premium; (3) whether QA and support shrink as their task exposure
suggests; (4) whether Mexico's technology employment grows faster than its
coarse official codes can show.

---

## 11. What the evidence does not support

- **"AI is causing mass technology unemployment."** Not shown. Employment is
  5.9 million and projected to grow 8.3%; the Information sector is 12% below its
  2022 peak for many reasons, and this design cannot attribute that to AI.
- **"AI will automate software engineers."** Exposure indices say much of the
  *task content* is exposed, not that the occupation disappears. BLS projects
  +8.9% growth for software developers through 2035.
- **"Mexico is far behind in AI exposure."** Not established. The posting-based
  index is too thin in Mexico (2 identifiable postings) to compare; what is
  documented is a gap in employment scale and wages, not in exposure.
- **"AI skills pay more."** The data show a 13.2% higher median for AI-skill
  postings, but this is an association confounded by role, seniority and
  country; it is not a causal estimate.
- **Precise country rankings from postings.** The panel is dominated by
  Hacker News and remote/English postings, and 58% of postings have no
  identifiable country.

---

## 12. Data-driven conclusions

1. **Treat AI as a task-level force, not an occupation-level verdict.** All
   technology roles are highly exposed; the meaningful difference is the balance
   between automation and augmentation. Roles with high augmentation and high
   judgment (IT management, systems analysis, data science, cybersecurity) have
   the best combination of exposure and demand.
2. **The most vulnerable profiles are routine-heavy and low-augmentation:**
   QA/testing, tier-1 support, junior web production and data entry. The
   evidence supports investing in test automation, quality engineering and
   platform skills rather than resisting the shift.
3. **The fastest-growing official roles are data science, cybersecurity and IT
   management.** They also have the strongest augmentation profiles. Supply
   constraints, not just demand, will determine outcomes.
4. **Skills that compound with AI are gaining:** Python, SQL, cloud
   infrastructure, data pipelines, LLM/ML tooling -- plus communication and
   leadership, whose mentions grew faster than most technical skills.
5. **The US-Mexico gap is one of scale and pay, not exposure.** Mexico's
   technology workforce is roughly one-fifth the US size in mapped codes with a
   3-6x nominal wage gap. Both markets face the same AI capability frontier.
6. **Uncertainty is large and should be stated.** Posting samples are biased,
   exposure indices are relative, BLS projections are scenarios, and Mexico's
   occupational codes are coarse. The conclusions above are robust to those
   limits; finer rankings are not.

---

## Appendix: reproducibility

- Warehouse: `data/warehouse/tech_jobs.duckdb` (26 Gold tables).
- Snapshot: 2026-12-04; postings 2019-01-02 to 2026-12-04.
- Sources: 22 catalogued (13 validated, 1 with limits, 5 inaccessible, 3 not
  used). See `docs/DATA_SOURCES.md`.
- Methodology and weights: `docs/ANALYTICAL_METHODOLOGY.md`.
- Rebuild: `python scripts/run_pipeline.py --source all --with-dbt --with-exports`.
- Dashboard: `streamlit run dashboard/app.py`.
