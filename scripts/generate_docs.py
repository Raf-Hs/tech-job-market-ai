"""Generate docs/DATA_SOURCES.md and docs/DATA_DICTIONARY.md from their sources.

The catalog is generated from config/sources.yaml (the single source of truth)
and the dictionary from the live DuckDB warehouse schema, so documentation
cannot drift from the implementation.

Usage:
    python scripts/generate_docs.py
    python scripts/generate_docs.py --database data/warehouse/tech_jobs.duckdb
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import duckdb  # noqa: E402

from tech_jobs.config import get_settings, load_sources  # noqa: E402

SOURCE_TYPE_LABEL = {
    "official_statistics": "Official statistics",
    "official_projection": "Official projection",
    "official_occupational_database": "Official occupational database",
    "official_survey_microdata": "Official survey microdata",
    "research_estimate": "Research estimate",
    "job_posting_observation": "Job posting observation",
    "survey_research": "Survey / research",
    "macro_statistics": "Macro statistics",
    "search_interest": "Search interest",
}

TABLE_META = {    "dim_date": ("Date dimension", "One row per calendar day, 2019-2026.", "Generated."),
    "dim_country": ("Country dimension", "One row per country code, including XX (unknown/global).",
                    "US and MX are the primary markets. Macro columns are the latest World Bank year."),
    "dim_occupation": ("Occupation dimension", "One row per OEWS SOC (6-digit).",
                       "Combines OEWS employment and wages, BLS projections, O*NET features and AI exposure. "
                       "Role mapping comes from occupation_soc."),
    "dim_role": ("Analytical role dimension", "One row per role in the 16-role taxonomy.",
                 "Official employment exists only for roles with a dedicated primary SOC. Derived roles "
                 "are measured from postings."),
    "dim_skill": ("Skill dimension", "One row per curated skill.", "Taxonomy is defined in seeds/skills.csv."),
    "dim_industry": ("Industry dimension", "One row per industry key.",
                     "CES industry codes and Felten AIOE NAICS codes are prefixed to stay unique."),
    "dim_data_source": ("Data source dimension", "One row per catalogued source.", "Generated from config/sources.yaml."),
    "fct_occupation_employment": ("Occupation employment fact", "One row per SOC.",
                                  "Official OEWS 2025 and BLS 2025-2035 projections."),
    "fct_role_demand": ("Role demand fact", "One row per date, country and role.",
                        "Distinct postings, companies, remote share and salary observations."),
    "fct_job_postings": ("Posting fact", "One row per distinct posting.",
                         "Atomic posting grain behind the role and skill demand facts. source_key maps "
                         "to dim_data_source; salary fields are annualised but not yet converted."),
    "fct_skill_demand": ("Skill demand fact", "One row per date, country, role and skill.",
                         "postings_with_skill is a distinct posting count; posting_penetration "
                         "divides by total postings for the same grain."),
    "fct_labor_market_monthly": ("Labour market fact", "One row per BLS series and month.",
                                 "CES employment and JOLTS openings, hires, quits and layoffs for the "
                                 "Information sector and comparison series."),
    "fct_country_context": ("Country context fact", "One row per country (ISO3) and year.",
                            "World Bank indicators, including the official exchange rate used for "
                            "currency conversion."),
    "fct_salary_observations": ("Salary fact", "One row per posting with an explicit salary.",
                                "annual_salary_*_usd are converted with World Bank PA.NUS.FCRF. "
                                "is_plausible flags midpoints between 5,000 and 1,500,000 USD."),
    "fct_mexico_employment": ("Mexico employment fact", "One row per role and ENOE period.",
                              "ENOE 2026 Q2, mapped through the SINCO crosswalk. Income is monthly MXN."),
    "fct_country_occupation": ("Country occupation fact", "One row per country, year and ISCO-08 group.",
                               "ILOSTAT; one-digit ISCO groups only, so it is context, not role detail."),
    "fct_industry_ai_exposure": ("Industry AI exposure fact", "One row per NAICS code.",
                                 "Felten AIOE industry exposure and its percentile."),
    "mart_role_ai_exposure": ("AI exposure mart", "One row per technology role.",
                              "Blended exposure, automation, augmentation, salary and posting demand. "
                              "Exposure coverage reports the share of role employment with a measure."),
    "mart_country_comparison": ("Country comparison mart", "One row per country.",
                                "Postings, salaries, macro context, occupational structure and "
                                "posting-weighted AI exposure."),
    "mart_skill_trends": ("Skill trend mart", "One row per country, skill and month.",
                          "Posting counts, penetration, 3-month average, YoY growth and monthly rank."),
    "mart_salary_benchmarks": ("Salary benchmark mart", "One row per role, country, source, currency and year.",
                               "Median and IQR in local currency and USD; plausible observations only."),
    "mart_posting_trends": ("Posting trend mart", "One row per country, role and month.",
                            "Postings, 3-month average, YoY growth and country tech share."),
    "mart_displacement_risk": ("Displacement risk mart", "One row per technology role.",
                               "Composite risk score (45% automation, 30% exposure, 25% inverse augmentation), "
                               "risk quartile and observed posting change. This is an analytical heuristic, "
                               "not a probability of job loss."),
    "mart_ai_skill_adoption": ("AI skill adoption mart", "One row per country and year.",
                               "Distinct tech postings and distinct postings mentioning an AI skill. "
                               "is_partial_year marks the incomplete current year."),
    "mart_mexico_vs_us": ("Mexico vs US mart", "One row per role with data in either country.",
                          "Employment, wage ratios and exposure. Mexico SINCO mapping is coarse."),
    "mart_executive_kpis": ("Executive KPI mart", "One row per metric_key.",
                            "Headline metrics used by the dashboard and the executive report. "
                            "Every row carries its definition in the description column."),
    "mart_salary_evolution": ("Salary evolution mart", "One row per role and year.",
                              "Median, p25 and p75 explicit salary in USD with year-over-year change. "
                              "Small samples are kept but should be read with the observations count."),
    "mart_industry_wage_index": ("Industry wage index mart", "One row per CES wage series and month.",
                                 "Average hourly earnings indexed to the first month = 100, with YoY change."),
    "mart_role_momentum": ("Role momentum mart", "One row per technology role.",
                           "Posting change, BLS projection, exposure and a heuristic momentum score "
                           "(50% posting momentum, 50% projected growth) with a quadrant label."),
    "mart_country_skill_specialization": ("Country skill specialisation mart",
                                          "One row per country and skill (>= 10 postings).",
                                          "Location quotient of skill share versus the global share in "
                                          "the latest 12 months of postings."),
    "mart_source_quality_scorecard": ("Posting source quality scorecard", "One row per posting source.",
                                      "Measured coverage, disclosure, richness, freshness and duplication, "
                                      "plus a weighted percentile score. The score ranks collected sources; "
                                      "it is not a representativeness measure."),
    "mart_posting_duplicates": ("Posting duplicate groups", "One row per canonical posting group with >= 2 postings.",
                                "Canonical key is employer + title + country + month. Cross-source groups are "
                                "the candidates for de-duplication; within-source groups are reposts."),
    "mart_country_source_coverage": ("Country-source posting coverage", "One row per country and source.",
                                     "share_of_source is the country mix of a source; share_of_country is "
                                     "the source mix of a country."),
    "mart_skill_cooccurrence": ("Skill co-occurrence mart", "One row per unordered skill pair (>= 20 postings).",
                                "Support, directional confidence and lift. Lift > 1 means the pair appears "
                                "together more than independence predicts; this is association, not causation."),
    "mart_skill_salary": ("Skill salary mart", "One row per skill (>= 20 salary observations).",
                          "Median, p25 and p75 explicit salary in USD and the premium versus all salary "
                          "postings. Samples overlap and are not adjusted for role, seniority or country."),
    "mart_skill_role_matrix": ("Skill-role matrix mart", "One row per role and skill (>= 10 postings).",
                               "Skill penetration within a role and the skill's rank in that role."),
    "mart_posting_forecast": ("Posting forecast mart", "One row per series and month (history + 12-month forecast).",
                              "Produced by scripts/run_forecasts.py, not dbt. Methods are backtested against "
                              "a naive baseline; intervals are approximate 95% bands."),
    "mart_skill_momentum": ("Skill momentum mart", "One row per skill and year.",
                            "Annual penetration, YoY and 3-year change and a descriptive trend label on a "
                            "single posting source, so source-mix changes cannot look like skill growth."),
    "mart_skill_pair_trends": ("Skill pair trends mart", "One row per year and unordered skill pair (>= 20 postings).",
                               "Support, lift, year-over-year lift change and AI-pair flags. Association, not "
                               "causation, and mentions are not proficiency."),
    "mart_skill_role_shift": ("Skill-role shift mart", "One row per year, skill and role.",
                              "Role composition of each skill, with 3-year share change and role rank."),
    "mart_role_demand_vs_employment": ("Demand vs employment mart", "One row per technology role.",
                                       "Compares posting share with official employment share. "
                                       "demand_concentration > 1 means more posting demand than employment share. "
                                       "Roles without a dedicated SOC have no official denominator."),
    "mart_country_indicator_context": ("Country indicator context", "One row per country, indicator and latest year.",
                                       "World Bank values with rank across the six countries and ratio to the US. "
                                       "country_key is ISO2; country_iso3 preserves the source code."),
    "mart_country_tech_readiness": ("Technology readiness comparison", "One row per country.",
                                     "Equal-weight percentile composite of R&D, researchers, tertiary enrolment, "
                                     "internet, broadband and high-tech exports (>= 4 components). "
                                     "A descriptive ranking of six countries, not an official index."),
    "mart_data_quality": ("Data quality mart", "One row per dataset and check.",
                          "Row counts, duplicate keys, null keys, freshness and coverage. "
                          "status is pass, warn, fail or info."),
}

OBS_META = {
    "pipeline_runs": ("Pipeline run registry", "One row per run_id.",
                      "Status, timings, environment, git commit, source and row counts, error details. "
                      "Imported history is marked imported-manifest."),
    "source_events": ("Source execution events", "One row per run_id and source.",
                      "Per-source attempt with status, duration, rows and error."),
    "dataset_metrics": ("Dataset metrics", "One row per run, source, dataset and batch.",
                        "Records, duplicates, nulls, columns, schema hash, freshness and write time."),
    "quality_results": ("dbt quality history", "One row per run_id and dbt test.",
                        "Status, severity, failures, execution time and message from dbt artifacts."),
    "anomalies": ("Detected anomalies", "One row per anomaly_id.",
                  "Explainable alerts: type, severity, observed value, expected range, message and time."),
    "source_health": ("Source health", "One row per source.",
                      "Last attempt and success, consecutive failures, rows last run, rolling median and "
                      "volume change."),
    "quality_by_run": ("Quality summary view", "One row per run_id.",
                       "Passed, warned and failed dbt checks per run."),
}


def generate_data_sources(path: Path) -> None:
    sources = load_sources()
    counts: dict[str, int] = {}
    for s in sources:
        counts[s["status"]] = counts.get(s["status"], 0) + 1

    lines = [
        "# Data Sources",
        "",
        "> Generated from `config/sources.yaml` by `scripts/generate_docs.py`. "
        "Do not edit by hand.",
        "",
        f"Catalogued sources: **{len(sources)}** "
        f"({counts.get('validated', 0)} validated, "
        f"{counts.get('validated_with_limits', 0)} validated with limits, "
        f"{counts.get('inaccessible', 0)} inaccessible, "
        f"{counts.get('not_used', 0)} deliberately not used).",
        "",
        "Status definitions:",
        "",
        "- `validated` -- downloaded and ingested successfully in this build.",
        "- `validated_with_limits` -- ingested, but coverage or classification detail is limited.",
        "- `inaccessible` -- exists, but blocked or requires credentials not available here.",
        "- `not_used` -- accessible or not, it was deliberately excluded on methodological grounds.",
        "",
        "No source is marked as used unless its data is present in `data/bronze` and traceable "
        "through the `dim_data_source` table.",
        "",
        "## Summary",
        "",
        "| id | owner | type | status |",
        "| --- | --- | --- | --- |",
    ]
    for s in sources:
        lines.append(
            f"| `{s['id']}` | {s['owner']} | {SOURCE_TYPE_LABEL.get(s['source_type'], s['source_type'])} "
            f"| `{s['status']}` |"
        )

    lines += ["", "## Source details", ""]
    for s in sources:
        lines += [
            f"### {s['name']} (`{s['id']}`)",
            "",
            f"- **Data owner:** {s['owner']}",
            f"- **Source URL:** <{s['url']}>",
            f"- **Collection method:** {s.get('method', 'n/a')}",
            f"- **Source type:** {SOURCE_TYPE_LABEL.get(s['source_type'], s['source_type'])}",
            f"- **Update frequency:** {s['frequency']}",
            f"- **Data availability:** {s['availability']}",
            f"- **Licensing restrictions:** {s['license']}",
            f"- **Limitations:** {s['limitations']}",
            f"- **Used for:** {s['used_for']}",
            f"- **Status in this build:** `{s['status']}`",
            "",
        ]

    path.write_text("\n".join(lines), encoding="utf-8")


def generate_data_dictionary(db_path: Path, path: Path) -> None:
    if not db_path.exists():
        raise SystemExit(f"Warehouse not found: {db_path}")
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        tables = [row[0] for row in con.execute(
            "select table_name from information_schema.tables "
            "where table_schema = 'main_gold' and table_type = 'BASE TABLE' order by 1"
        ).fetchall()]
        lines = [
            "# Data Dictionary",
            "",
            "> Generated from the live DuckDB Gold schema by `scripts/generate_docs.py`. "
            "Do not edit by hand.",
            "",
            f"Warehouse: `data/warehouse/tech_jobs.duckdb` (built {date.today().isoformat()}).",
            "",
            "Schemas:",
            "",
            "- `main_seeds` -- dbt seeds (taxonomies and reference data).",
            "- `main_silver` -- staging views and intermediate tables.",
            "- `main_gold` -- dimensions, facts and analytics marts documented below.",
            "",
            "## Gold tables",
            "",
        ]
        for table in tables:
            purpose, grain, notes = TABLE_META.get(table, ("Gold table", "n/a", ""))
            columns = con.execute(f"describe main_gold.{table}").fetchall()
            rows = con.execute(f"select count(*) from main_gold.{table}").fetchone()[0]
            lines += [
                f"### `{table}`",
                "",
                f"**Purpose:** {purpose}  ",
                f"**Grain:** {grain}  ",
                f"**Rows in this build:** {rows:,}",
                "",
            ]
            if notes:
                lines += [notes, ""]
            lines += ["| column | type |", "| --- | --- |"]
            for col in columns:
                lines.append(f"| `{col[0]}` | `{col[1]}` |")
            lines.append("")

        obs_tables = con.execute(
            "select table_name, table_type from information_schema.tables "
            "where table_schema = 'observability' order by 1"
        ).fetchall()
        if obs_tables:
            lines += [
                "## Observability tables and views",
                "",
                "Operational metadata written by `src/tech_jobs/observability.py` and "
                "`scripts/obs.py`. See [DATA_OBSERVABILITY.md](DATA_OBSERVABILITY.md).",
                "",
            ]
            for table, table_type in obs_tables:
                purpose, grain, notes = OBS_META.get(
                    table, ("Observability object", "n/a", "")
                )
                columns = con.execute(f'describe observability."{table}"').fetchall()
                rows = con.execute(f'select count(*) from observability."{table}"').fetchone()[0]
                lines += [
                    f"### `observability.{table}` ({table_type.lower()})",
                    "",
                    f"**Purpose:** {purpose}  ",
                    f"**Grain:** {grain}  ",
                    f"**Rows in this build:** {rows:,}",
                    "",
                ]
                if notes:
                    lines += [notes, ""]
                lines += ["| column | type |", "| --- | --- |"]
                for col in columns:
                    lines.append(f"| `{col[0]}` | `{col[1]}` |")
                lines.append("")
    finally:
        con.close()
    path.write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    settings = get_settings()
    parser = argparse.ArgumentParser(description="Generate data documentation")
    parser.add_argument("--database", default=str(settings.warehouse))
    parser.add_argument("--docs-dir", default=str(settings.project_root / "docs"))
    args = parser.parse_args(argv)
    docs = Path(args.docs_dir)
    docs.mkdir(parents=True, exist_ok=True)
    generate_data_sources(docs / "DATA_SOURCES.md")
    generate_data_dictionary(Path(args.database), docs / "DATA_DICTIONARY.md")
    print(f"Wrote {docs / 'DATA_SOURCES.md'}")
    print(f"Wrote {docs / 'DATA_DICTIONARY.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
