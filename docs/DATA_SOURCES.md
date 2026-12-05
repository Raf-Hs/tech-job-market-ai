# Data Sources

> Generated from `config/sources.yaml` by `scripts/generate_docs.py`. Do not edit by hand.

Catalogued sources: **24** (15 validated, 1 validated with limits, 5 inaccessible, 3 deliberately not used).

Status definitions:

- `validated` -- downloaded and ingested successfully in this build.
- `validated_with_limits` -- ingested, but coverage or classification detail is limited.
- `inaccessible` -- exists, but blocked or requires credentials not available here.
- `not_used` -- accessible or not, it was deliberately excluded on methodological grounds.

No source is marked as used unless its data is present in `data/bronze` and traceable through the `dim_data_source` table.

## Summary

| id | owner | type | status |
| --- | --- | --- | --- |
| `bls_oews` | U.S. Bureau of Labor Statistics | Official statistics | `validated` |
| `bls_projections` | U.S. Bureau of Labor Statistics | Official projection | `validated` |
| `bls_ces` | U.S. Bureau of Labor Statistics | Official statistics | `validated` |
| `bls_jolts` | U.S. Bureau of Labor Statistics | Official statistics | `validated` |
| `onet` | U.S. Department of Labor, Employment and Training Administration | Official occupational database | `validated` |
| `eloundou_gpt_exposure` | Eloundou, Manning, Mishkin and Rock (OpenAI), 2023 | Research estimate | `validated` |
| `felten_aioe` | Felten, Raj and Seamans (2021) | Research estimate | `validated` |
| `remotive` | Remotive | Job posting observation | `validated` |
| `arbeitnow` | Arbeitnow | Job posting observation | `validated` |
| `remoteok` | Remote OK | Job posting observation | `validated` |
| `jobicy` | Jobicy | Job posting observation | `validated` |
| `himalayas` | Himalayas | Job posting observation | `validated` |
| `hackernews_whoishiring` | Hacker News / Y Combinator; Algolia search API | Job posting observation | `validated` |
| `worldbank` | World Bank | Macro statistics | `validated` |
| `ilostat` | International Labour Organization | Official statistics | `validated_with_limits` |
| `inegi_enoe` | Instituto Nacional de Estadistica y Geografia (INEGI), Mexico | Official survey microdata | `validated` |
| `wef_future_of_jobs` | World Economic Forum | Survey / research | `not_used` |
| `oecd_employment_outlook` | OECD | Research estimate | `inaccessible` |
| `imf_ai_preparedness` | International Monetary Fund | Research estimate | `inaccessible` |
| `google_trends` | Google | Search interest | `not_used` |
| `kaggle_job_postings` | Various Kaggle dataset authors | Job posting observation | `not_used` |
| `census_acs` | U.S. Census Bureau | Official statistics | `inaccessible` |
| `usajobs` | U.S. Office of Personnel Management | Job posting observation | `inaccessible` |
| `adzuna` | Adzuna | Job posting observation | `inaccessible` |

## Source details

### BLS Occupational Employment and Wage Statistics (OEWS) (`bls_oews`)

- **Data owner:** U.S. Bureau of Labor Statistics
- **Source URL:** <https://download.bls.gov/pub/time.series/oe/>
- **Collection method:** Bulk flat-file download (oe.data.1.AllData, oe.occupation, oe.datatype), filtered to national cross-industry series.
- **Source type:** Official statistics
- **Update frequency:** Annual (May estimates; released the following spring)
- **Data availability:** Public, no API key. BLS blocks automated access to www.bls.gov HTML pages, but the download.bls.gov bulk host is accessible with a polite user agent.
- **Licensing restrictions:** U.S. federal government work; public domain (17 U.S.C. 105). BLS attribution requested.
- **Limitations:** 2025 snapshot only in the current bulk file; OEWS is a survey with relative standard errors; does not isolate data engineers, data analysts, DevOps or ML engineers as separate SOC codes.
- **Used for:** Employment levels, official wages, occupation taxonomy validation, salary comparisons.
- **Status in this build:** `validated`

### BLS Employment Projections 2025-2035 (`bls_projections`)

- **Data owner:** U.S. Bureau of Labor Statistics
- **Source URL:** <https://data.bls.gov/projections/occupationProj>
- **Collection method:** Parse the official occupation projections HTML table (831 occupations).
- **Source type:** Official projection
- **Update frequency:** Annual / biennial projection cycle
- **Data availability:** Public. The projections application page is accessible even though several www.bls.gov download URLs return HTTP 403.
- **Licensing restrictions:** Public domain (U.S. federal government work).
- **Limitations:** Projections are model-based scenarios, not forecasts; 2025 base-year employment can differ slightly from OEWS published estimates; no Mexico coverage.
- **Used for:** 2025-2035 occupation growth, openings and outlook.
- **Status in this build:** `validated`

### BLS Current Employment Statistics (CES) (`bls_ces`)

- **Data owner:** U.S. Bureau of Labor Statistics
- **Source URL:** <https://api.bls.gov/publicAPI/v2/timeseries/data/>
- **Collection method:** BLS Public Data API v2, POST requests with explicit series IDs.
- **Source type:** Official statistics
- **Update frequency:** Monthly
- **Data availability:** Public, no key required; 25 series per query, 10-year span and daily query limits without a key. An optional BLS_API_KEY raises limits.
- **Licensing restrictions:** Public domain (U.S. federal government work).
- **Limitations:** Industry-level, not occupation-level; Information sector is broader than technology; preliminary values are revised.
- **Used for:** Historical technology-industry employment trend and current labor-market context.
- **Status in this build:** `validated`

### BLS Job Openings and Labor Turnover Survey (JOLTS) (`bls_jolts`)

- **Data owner:** U.S. Bureau of Labor Statistics
- **Source URL:** <https://api.bls.gov/publicAPI/v2/timeseries/data/>
- **Collection method:** BLS Public Data API v2, Information-sector series (openings, hires, quits, layoffs and discharges).
- **Source type:** Official statistics
- **Update frequency:** Monthly
- **Data availability:** Public, no key required (same limits as CES).
- **Licensing restrictions:** Public domain (U.S. federal government work).
- **Limitations:** Information-sector aggregate; job openings are not the same as hires; sector definition changed over time.
- **Used for:** Hiring demand, churn and displacement context.
- **Status in this build:** `validated`

### O*NET Database 29.3 (`onet`)

- **Data owner:** U.S. Department of Labor, Employment and Training Administration
- **Source URL:** <https://www.onetcenter.org/dl_files/database/db_29_3_text.zip>
- **Collection method:** Versioned ZIP download; parse tasks, skills, work activities, technology skills, emerging tasks, alternate titles.
- **Source type:** Official occupational database
- **Update frequency:** Quarterly / annual releases
- **Data availability:** Public download, no key. Version pinned to 29.3 for reproducibility.
- **Licensing restrictions:** O*NET database is publicly available; O*NET content is licensed under CC BY 4.0 (attribution required).
- **Limitations:** Task and skill ratings are survey-based and U.S.-centric; emerging tasks are sparse for some occupations; text indicators require heuristic classification.
- **Used for:** Task content, skill requirements, automation/augmentation features, emerging-task evidence, title aliases.
- **Status in this build:** `validated`

### GPTs are GPTs occupation exposure dataset (`eloundou_gpt_exposure`)

- **Data owner:** Eloundou, Manning, Mishkin and Rock (OpenAI), 2023
- **Source URL:** <https://raw.githubusercontent.com/openai/GPTs-are-GPTs/main/data/occ_level.csv>
- **Collection method:** Download published occupation-level CSV (GPT-4 ratings and human ratings).
- **Source type:** Research estimate
- **Update frequency:** Static (2023 publication)
- **Data availability:** Public GitHub repository, no key.
- **Licensing restrictions:** Repository license applies; cite the paper and dataset.
- **Limitations:** Exposure is not automation or displacement; U.S. O*NET task structure; GPT-4-era ratings; beta/gamma are weighted exposure levels, not official statistics.
- **Used for:** Primary AI exposure measure and direct/complementary exposure decomposition.
- **Status in this build:** `validated`

### AI Occupational Exposure (AIOE) index (`felten_aioe`)

- **Data owner:** Felten, Raj and Seamans (2021)
- **Source URL:** <https://raw.githubusercontent.com/AIOE-Data/AIOE/main/AIOE_DataAppendix.xlsx>
- **Collection method:** Download published Excel appendix; read Appendix A (AIOE by SOC).
- **Source type:** Research estimate
- **Update frequency:** Static (2021 publication)
- **Data availability:** Public GitHub repository, no key.
- **Licensing restrictions:** Academic dataset; cite Felten, Raj and Seamans (2021), Strategic Management Journal.
- **Limitations:** Standardized relative index, not a probability; based on AI application overlap with O*NET abilities; U.S. SOC structure.
- **Used for:** Secondary AI exposure measure, robustness and triangulation.
- **Status in this build:** `validated`

### Remotive public remote-jobs API (`remotive`)

- **Data owner:** Remotive
- **Source URL:** <https://remotive.com/api/remote-jobs>
- **Collection method:** Public JSON API, paginated/limited pull of current remote technology postings.
- **Source type:** Job posting observation
- **Update frequency:** Continuous (snapshot taken per run)
- **Data availability:** Public, no key; rate limits and terms apply.
- **Licensing restrictions:** Remotive API terms; postings are third-party content. Store for analysis, do not redistribute full descriptions.
- **Limitations:** Remote-only, global, startup/scale-up skew; current snapshot only; inconsistent salary fields; not a representative sample of all jobs.
- **Used for:** Current role and skill demand, salary observations where explicitly stated.
- **Status in this build:** `validated`

### Arbeitnow public job-board API (`arbeitnow`)

- **Data owner:** Arbeitnow
- **Source URL:** <https://www.arbeitnow.com/api/job-board-api>
- **Collection method:** Public JSON API, paginated pull of current postings.
- **Source type:** Job posting observation
- **Update frequency:** Continuous (snapshot taken per run)
- **Data availability:** Public, no key.
- **Licensing restrictions:** Arbeitnow API terms; third-party postings.
- **Limitations:** Germany/Europe-heavy; remote and visa-sponsorship fields vary; current snapshot only; no historical archive via API.
- **Used for:** European demand observations and country mix.
- **Status in this build:** `validated`

### Remote OK public API (`remoteok`)

- **Data owner:** Remote OK
- **Source URL:** <https://remoteok.com/api>
- **Collection method:** Public JSON feed of recent remote jobs.
- **Source type:** Job posting observation
- **Update frequency:** Continuous (snapshot taken per run)
- **Data availability:** Public feed, no key; attribution/link-back required by terms.
- **Licensing restrictions:** Remote OK terms; third-party postings.
- **Limitations:** Small recent window; remote-only; tech-heavy; salary fields are self-reported and often missing.
- **Used for:** Current remote demand, salary observations.
- **Status in this build:** `validated`

### Jobicy remote jobs API (`jobicy`)

- **Data owner:** Jobicy
- **Source URL:** <https://jobicy.com/api/v2/remote-jobs>
- **Collection method:** Public JSON feed of remote jobs with industry, level, location and optional salary fields.
- **Source type:** Job posting observation
- **Update frequency:** Continuous (snapshot taken per run)
- **Data availability:** Public, no key; the provider documents rate limits and a migration to a newer endpoint.
- **Licensing restrictions:** Jobicy terms; third-party postings.
- **Limitations:** Remote-only; current snapshot; salary fields are optional; industry tags are provider-assigned.
- **Used for:** Additional remote posting coverage, role and skill demand, salary observations.
- **Status in this build:** `validated`

### Himalayas remote jobs API (`himalayas`)

- **Data owner:** Himalayas
- **Source URL:** <https://himalayas.app/jobs/api>
- **Collection method:** Public JSON feed with cursor pagination, location restrictions, categories and optional salary fields.
- **Source type:** Job posting observation
- **Update frequency:** Continuous (snapshot taken per run)
- **Data availability:** Public, no key.
- **Licensing restrictions:** Himalayas terms; third-party postings.
- **Limitations:** Remote-only; current snapshot; location restrictions list eligible countries rather than a single office; salary often missing.
- **Used for:** Additional remote posting coverage, country eligibility, role and skill demand.
- **Status in this build:** `validated`

### Hacker News "Who is hiring?" threads (`hackernews_whoishiring`)

- **Data owner:** Hacker News / Y Combinator; Algolia search API
- **Source URL:** <https://hn.algolia.com/api/v1/>
- **Collection method:** Discover monthly "Ask HN: Who is hiring?" threads and fetch top-level comments through the public Algolia API.
- **Source type:** Job posting observation
- **Update frequency:** Monthly threads, continuous API
- **Data availability:** Public, no key; Algolia rate limits apply. This is an unofficial but widely used public API.
- **Licensing restrictions:** HN content remains owned by its authors; use for aggregate analysis with attribution and links; do not republish full comment text.
- **Limitations:** Self-selected startup/tech audience; comment format is unstructured; location and salary are often missing; not representative of the whole labor market.
- **Used for:** Historical posting demand and skill trends, 2019-present, with consistent methodology.
- **Status in this build:** `validated`

### World Bank Open Data (`worldbank`)

- **Data owner:** World Bank
- **Source URL:** <https://api.worldbank.org/v2/>
- **Collection method:** Public REST API for country indicators (unemployment, GDP per capita, internet use, R&D, tertiary education, exchange rate, PPP conversion).
- **Source type:** Macro statistics
- **Update frequency:** Annual / quarterly depending on indicator
- **Data availability:** Public, no key.
- **Licensing restrictions:** World Bank Open Data terms (CC BY 4.0 for most datasets).
- **Limitations:** Annual frequency, missing values for some country-years, harmonized definitions may differ from national sources.
- **Used for:** Country context, currency conversion and Mexico-US comparison controls.
- **Status in this build:** `validated`

### ILOSTAT employment by occupation (`ilostat`)

- **Data owner:** International Labour Organization
- **Source URL:** <https://rplumber.ilo.org/data/indicator/>
- **Collection method:** Public R-plumber data API, indicator EMP_TEMP_SEX_OCU_NB_A.
- **Source type:** Official statistics
- **Update frequency:** Annual
- **Data availability:** Public, no key; Canada coverage is limited in this indicator.
- **Licensing restrictions:** ILOSTAT terms; cite ILO.
- **Limitations:** One-digit ISCO-08 groups only for several countries, including Mexico; cannot isolate detailed technology occupations.
- **Used for:** Cross-country occupational structure context; not used for detailed role estimates.
- **Status in this build:** `validated_with_limits`

### INEGI National Survey of Occupation and Employment (ENOE) (`inegi_enoe`)

- **Data owner:** Instituto Nacional de Estadistica y Geografia (INEGI), Mexico
- **Source URL:** <https://en.www.inegi.org.mx/programas/enoe/15ymas/>
- **Collection method:** Discover and download the latest quarterly open-data ZIP; parse COE1 (occupation) and COE2 (income) person files with expansion factors.
- **Source type:** Official survey microdata
- **Update frequency:** Quarterly
- **Data availability:** Public download, no token. The latest discovered release at build time was 2026 Q2.
- **Licensing restrictions:** INEGI open-data terms; cite INEGI.
- **Limitations:** SINCO occupation codes are coarse for technology (software developers and analysts are combined); income is self-reported; sample survey with sampling error; informal employment.
- **Used for:** Mexico employment and income by occupation, US-Mexico structural comparison.
- **Status in this build:** `validated`

### WEF Future of Jobs Report 2025 (`wef_future_of_jobs`)

- **Data owner:** World Economic Forum
- **Source URL:** <https://www.weforum.org/publications/the-future-of-jobs-report-2025/>
- **Collection method:** Not machine-ingested; used as research context and methodology reference only.
- **Source type:** Survey / research
- **Update frequency:** Biennial
- **Data availability:** Web page returned HTTP 403 to automated clients during validation; report remains publicly readable in a browser.
- **Licensing restrictions:** WEF terms; cite the report.
- **Limitations:** Employer survey, not official statistics; global aggregates; not directly comparable to BLS or ENOE.
- **Used for:** Context and qualitative triangulation only; no WEF figures are fabricated or ingested.
- **Status in this build:** `not_used`

### OECD Employment Outlook / AI and employment research (`oecd_employment_outlook`)

- **Data owner:** OECD
- **Source URL:** <https://www.oecd.org/en/publications/oecd-employment-outlook-2023_08785bba-en.html>
- **Collection method:** Not machine-ingested; methodology reference only.
- **Source type:** Research estimate
- **Update frequency:** Annual
- **Data availability:** OECD web pages are protected by a bot challenge (HTTP 403/Cloudflare) for automated clients.
- **Licensing restrictions:** OECD terms; cite the publication.
- **Limitations:** Research estimates and policy analysis, not raw microdata; no machine-readable endpoint used here.
- **Used for:** Methodology framing and qualitative context only.
- **Status in this build:** `inaccessible`

### IMF AI Preparedness Index (`imf_ai_preparedness`)

- **Data owner:** International Monetary Fund
- **Source URL:** <https://www.imf.org/>
- **Collection method:** Not ingested; IMF media endpoints returned HTTP 403.
- **Source type:** Research estimate
- **Update frequency:** Periodic
- **Data availability:** Inaccessible to this build's automated client.
- **Licensing restrictions:** IMF terms.
- **Limitations:** Country-level index, not occupation-level; access restricted.
- **Used for:** Not used.
- **Status in this build:** `inaccessible`

### Google Trends (`google_trends`)

- **Data owner:** Google
- **Source URL:** <https://trends.google.com/>
- **Collection method:** Not used. No stable official API; unofficial clients are fragile and subject to terms-of-service constraints.
- **Source type:** Search interest
- **Update frequency:** Continuous
- **Data availability:** No official public API for this use case; scraping is not appropriate.
- **Licensing restrictions:** Google Terms of Service.
- **Limitations:** Search interest is not job demand; normalization and sampling are opaque.
- **Used for:** Not used; documented as a rejected source.
- **Status in this build:** `not_used`

### Kaggle historical technology job postings datasets (`kaggle_job_postings`)

- **Data owner:** Various Kaggle dataset authors
- **Source URL:** <https://www.kaggle.com/datasets>
- **Collection method:** Not used. Kaggle downloads require authentication and dataset licences vary.
- **Source type:** Job posting observation
- **Update frequency:** Static / irregular
- **Data availability:** Requires Kaggle API credentials; not accessible anonymously in this build.
- **Licensing restrictions:** Dataset-specific; redistribution restrictions.
- **Limitations:** Provenance, deduplication and coverage are inconsistent across datasets.
- **Used for:** Not used; HN + public APIs provide traceable alternatives.
- **Status in this build:** `not_used`

### U.S. Census Bureau American Community Survey (`census_acs`)

- **Data owner:** U.S. Census Bureau
- **Source URL:** <https://api.census.gov/data/>
- **Collection method:** Attempted; the API now requires a key and returned a "Missing Key" response.
- **Source type:** Official statistics
- **Update frequency:** Annual / 5-year
- **Data availability:** Requires a free API key. Not configured in this build.
- **Licensing restrictions:** Public domain (U.S. federal government work).
- **Limitations:** Occupation detail varies by table; key required.
- **Used for:** Not used.
- **Status in this build:** `inaccessible`

### USAJOBS API (`usajobs`)

- **Data owner:** U.S. Office of Personnel Management
- **Source URL:** <https://developer.usajobs.gov/>
- **Collection method:** Not used; requires API key and email registration.
- **Source type:** Job posting observation
- **Update frequency:** Continuous
- **Data availability:** Requires credentials.
- **Licensing restrictions:** USAJOBS terms.
- **Limitations:** Federal jobs only; not representative of the private tech market.
- **Used for:** Not used.
- **Status in this build:** `inaccessible`

### Adzuna Jobs API (`adzuna`)

- **Data owner:** Adzuna
- **Source URL:** <https://developer.adzuna.com/>
- **Collection method:** Not used; requires app_id and app_key.
- **Source type:** Job posting observation
- **Update frequency:** Continuous
- **Data availability:** Requires credentials; free tier available on request.
- **Licensing restrictions:** Adzuna terms.
- **Limitations:** Coverage varies by country; salary data modeled for some listings.
- **Used for:** Not used.
- **Status in this build:** `inaccessible`
