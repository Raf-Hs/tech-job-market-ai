"""Reproducible analytical reports.

Each finding bundles the question, metric definition, source datasets,
transformation models, filters, observation period, methodology, limitations
and a SQL query. Running the command regenerates the markdown report from the
warehouse, so any headline number can be traced and reproduced.

Usage (from the repository root):
    python scripts/analytics.py --list
    python scripts/analytics.py --finding all
    python scripts/analytics.py --finding role_ai_exposure
    python scripts/analytics.py --finding all --out-dir docs/reports
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tech_jobs.config import get_settings  # noqa: E402


@dataclass(frozen=True)
class Finding:
    finding_id: str
    title: str
    question: str
    metric_definition: str
    source_datasets: str
    transformation_models: str
    filters: str
    observation_period: str
    methodology: str
    limitations: str
    sql: str
    summary_sql: str | None = None
    summary_label: str = ""
    extra: list[tuple[str, str]] = field(default_factory=list)


FINDINGS: list[Finding] = [
    Finding(
        finding_id="role_ai_exposure",
        title="AI exposure ranking of technology roles",
        question="Which technology roles have the highest measured AI exposure?",
        metric_definition=(
            "overall_exposure_index = 0.65 * Eloundou gamma + 0.35 * AIOE percentile, "
            "renormalised when a component is missing. Automation and augmentation are "
            "separate weighted indices on a 0-1 scale."
        ),
        source_datasets="Bronze: Eloundou GPT exposure, Felten AIOE, O*NET 29.3, BLS OEWS, BLS projections.",
        transformation_models=(
            "stg_eloundou, stg_felten, int_onet_soc_features, int_occupation_exposure, "
            "int_role_soc_bridge, int_role_exposure, dim_role, mart_role_ai_exposure"
        ),
        filters="Technology roles only (role_taxonomy.is_tech).",
        observation_period="O*NET 29.3, Eloundou 2023, Felten 2021, OEWS 2025, projections 2025-2035.",
        methodology=(
            "Employment-weighted average of SOC-level exposure within each role. "
            "Percentiles are relative ranks across the SOC universe."
        ),
        limitations=(
            "Exposure is not displacement and the indices are not probabilities. "
            "AIOE uses 2010 SOC codes crosswalked to 2018 SOC. Some roles have no dedicated SOC."
        ),
        sql="""
            select role_name, overall_exposure_index, automation_index,
                   augmentation_index, human_judgment_index, exposure_band,
                   postings_last_12_months, median_salary_usd, pressure_tier
            from main_gold.mart_role_ai_exposure
            order by overall_exposure_index desc
        """,
        summary_sql="""
            select count(*) as roles,
                   round(median(overall_exposure_index), 4) as median_exposure,
                   round(min(overall_exposure_index), 4) as min_exposure,
                   round(max(overall_exposure_index), 4) as max_exposure
            from main_gold.mart_role_ai_exposure
        """,
        summary_label="Distribution",
    ),
    Finding(
        finding_id="automation_vs_augmentation",
        title="Automation versus augmentation across technology roles",
        question="Which roles lean toward task automation and which toward augmentation?",
        metric_definition=(
            "automation = 0.55 * percentile(E1) + 0.45 * routine_intensity; "
            "augmentation = 0.55 * percentile(E2) + 0.45 * cognitive_profile; "
            "correlation is Pearson across technology roles."
        ),
        source_datasets="Bronze: Eloundou GPT exposure, O*NET 29.3.",
        transformation_models="int_occupation_exposure, int_role_exposure, mart_role_ai_exposure",
        filters="Technology roles only.",
        observation_period="Static research measures (2021, 2023) with O*NET 29.3 task ratings.",
        methodology=(
            "The two indices are compared with a Pearson correlation. A strongly "
            "negative correlation would mean they are opposites; a weak one means "
            "they are distinct dimensions."
        ),
        limitations=(
            "The weights are normative. O*NET ratings are survey-based and US-centric. "
            "Correlation across 14 roles is descriptive."
        ),
        sql="""
            select role_name, automation_index, augmentation_index,
                   net_automation_pressure, augmentation_advantage, pressure_tier
            from main_gold.mart_role_ai_exposure
            order by automation_index desc
        """,
        summary_sql="""
            select round(corr(automation_index, augmentation_index), 4) as automation_augmentation_corr,
                   count(*) as roles
            from main_gold.mart_role_ai_exposure
        """,
        summary_label="Correlation",
    ),
    Finding(
        finding_id="country_comparison",
        title="Country comparison of technology labour markets",
        question="How do the six target markets differ in demand, pay and AI exposure?",
        metric_definition=(
            "Postings are distinct posting ids in the latest 12 months. Median salary is "
            "the USD midpoint of explicit salaries (>= 10 observations). Exposure is weighted "
            "by postings."
        ),
        source_datasets=(
            "Bronze: posting feeds (HN, Arbeitnow, Remotive, Remote OK, Jobicy, Himalayas), "
            "World Bank, ILOSTAT, BLS OEWS, INEGI ENOE."
        ),
        transformation_models="int_role_demand, int_country_demand, int_country_macro, fct_salary_observations, mart_country_comparison",
        filters="Six countries plus XX (unknown/global) in the mart; salary medians need >= 10 observations.",
        observation_period="Postings latest 12 months; World Bank through 2025; ILOSTAT latest year per country.",
        methodology=(
            "Counts and medians from the same warehouse, converted to USD with the World "
            "Bank official exchange rate (PA.NUS.FCRF)."
        ),
        limitations=(
            "Posting sources are not representative and are dominated by Hacker News. "
            "Country attribution uses text rules; 58% of postings are unknown/global. "
            "Nominal USD is not PPP-adjusted."
        ),
        sql="""
            select country_code, country_name, postings_last_12_months,
                   tech_postings_last_12_months, tech_posting_share,
                   salary_observations, median_salary_usd,
                   professional_employment_share, posting_weighted_ai_exposure
            from main_gold.mart_country_comparison
            order by postings_last_12_months desc
        """,
    ),
    Finding(
        finding_id="mexico_vs_us",
        title="United States versus Mexico by role",
        question="How does technology employment and pay compare between the US and Mexico?",
        metric_definition=(
            "US employment is OEWS 2025 summed over primary-owned SOCs. Mexico employment is "
            "ENOE 2026 Q2 mapped through SINCO. Wage ratio = US median annual wage / Mexico "
            "annualised median income converted at the official rate."
        ),
        source_datasets="Bronze: BLS OEWS, INEGI ENOE 2026 Q2, World Bank exchange rates.",
        transformation_models="int_role_official, int_mexico_role, int_fx_rates, dim_role, mart_mexico_vs_us",
        filters="Roles with data in either country; ENOE mapped SINCO codes only.",
        observation_period="US 2025; Mexico 2026 Q2.",
        methodology=(
            "Nominal medians. Mexico monthly income is annualised (x12) and converted to USD "
            "at the 2025 official average exchange rate."
        ),
        limitations=(
            "SINCO groups software developers and analysts together. Self-reported income. "
            "No PPP adjustment in the headline ratio. The mapping is coarse and documented."
        ),
        sql="""
            select role_name, us_employment, mx_employment, mx_to_us_employment_ratio,
                   us_median_wage_usd, mx_median_income_mxn, mx_median_income_usd,
                   us_to_mx_wage_ratio
            from main_gold.mart_mexico_vs_us
            order by us_employment desc nulls last
        """,
    ),
    Finding(
        finding_id="salary_benchmarks",
        title="Explicit salary distribution by role",
        question="What do postings that disclose pay offer by role?",
        metric_definition=(
            "Median, p25 and p75 of the annual USD salary midpoint for plausible observations "
            "(5,000-1,500,000 USD), all years."
        ),
        source_datasets="Bronze: posting feeds with explicit salary fields.",
        transformation_models="stg_postings, int_fx_rates, fct_salary_observations",
        filters="Technology postings with both salary bounds and a posting date; is_plausible.",
        observation_period="2019-2026 postings.",
        methodology="Direct percentiles of the converted midpoint. No adjustment for seniority, country or role.",
        limitations=(
            "Only about 10% of postings disclose pay and disclosure is selective. "
            "Samples overlap and are not representative."
        ),
        sql="""
            select role_key, count(*) as observations,
                   round(median(annual_salary_midpoint_usd)) as median_salary_usd,
                   round(quantile_cont(annual_salary_midpoint_usd, 0.25)) as p25_salary_usd,
                   round(quantile_cont(annual_salary_midpoint_usd, 0.75)) as p75_salary_usd
            from main_gold.fct_salary_observations
            where is_plausible
            group by 1
            order by median_salary_usd desc
        """,
    ),
    Finding(
        finding_id="skill_momentum",
        title="Source-adjusted skill momentum",
        question="Which skills gained or lost penetration without a change in source mix?",
        metric_definition=(
            "penetration = postings mentioning the skill / tech postings that year, on one "
            "source. yoy_change compares with the previous year; change_3y with three years "
            "earlier (>= 10 postings at the base). is_reliable requires >= 30 postings."
        ),
        source_datasets="Bronze: Hacker News Who is Hiring postings.",
        transformation_models="stg_postings, stg_posting_skills, dim_skill, mart_skill_momentum",
        filters="Hacker News, technology postings, reliable skill-years only in the report ordering.",
        observation_period="2019-2026, latest year shown.",
        methodology="Single-source restriction holds source composition constant. Distinct postings, not mentions.",
        limitations="Mentions are not proficiency. HN is self-selected. Percentage changes from small bases are volatile.",
        sql="""
            select skill_name, postings_with_skill, penetration, prior_penetration,
                   yoy_change, change_3y, trend_label
            from main_gold.mart_skill_momentum
            where year = (select max(year) from main_gold.mart_skill_momentum)
              and is_reliable
            order by yoy_change desc nulls last
        """,
    ),
    Finding(
        finding_id="skill_pairs",
        title="Skill combinations in the latest year",
        question="Which skills appear together more than independence would predict?",
        metric_definition=(
            "support = pair postings / tech postings; lift = support / (share A * share B). "
            "Minimum 20 co-occurring postings."
        ),
        source_datasets="Bronze: Hacker News Who is Hiring postings.",
        transformation_models="stg_postings, stg_posting_skills, dim_skill, mart_skill_pair_trends",
        filters="Single source, unordered pairs, >= 20 co-occurring postings.",
        observation_period="Latest year in the mart.",
        methodology="Co-occurrence within distinct postings; lift compares with independence.",
        limitations="Association, not causation. Mentions are not proficiency. Small counts inflate lift.",
        sql="""
            select skill_a_name, skill_b_name, n_pairs, support, lift, is_ai_pair
            from main_gold.mart_skill_pair_trends
            where year = (select max(year) from main_gold.mart_skill_pair_trends)
            order by lift desc
            limit 25
        """,
    ),
    Finding(
        finding_id="exposure_outcomes",
        title="Exposure versus projected growth and wages",
        question="Do occupations with higher AI exposure differ in projected growth or pay?",
        metric_definition=(
            "Pearson/Spearman correlations with 95% bootstrap intervals; OLS with HC1 robust "
            "standard errors controlling for log wage and O*NET job zone."
        ),
        source_datasets="Bronze: O*NET 29.3, Eloundou, Felten, BLS OEWS, BLS projections.",
        transformation_models="int_occupation_exposure, dim_occupation, mart_exposure_outcomes, mart_exposure_outcomes_ols",
        filters="Detailed SOCs with non-null exposure and outcome (n ~ 775).",
        observation_period="Cross-section: OEWS 2025 and projections 2025-2035.",
        methodology=(
            "Bootstrap resamples observation pairs 2,000 times with a fixed seed. OLS standard "
            "errors are HC1. Intervals use the normal approximation."
        ),
        limitations=(
            "Observational; cannot identify causal effects. Exposure shares O*NET sources with "
            "job zone. Projections are scenarios, not outcomes."
        ),
        sql="""
            select 'correlation' as kind, analysis_id as metric, n, estimate, ci_low, ci_high
            from main_gold.mart_exposure_outcomes
            union all
            select 'ols' as kind, model_id || ': ' || term as metric, n, estimate, ci_low, ci_high
            from main_gold.mart_exposure_outcomes_ols
            order by kind, metric
        """,
    ),
]


def _format_value(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        text = f"{value:,.4f}".rstrip("0").rstrip(".")
        return text if text else "0"
    return str(value).replace("|", "\\|").replace("\n", " ")


def to_markdown(frame) -> str:
    if frame is None or frame.empty:
        return "_No rows for the current snapshot._"
    columns = [str(c) for c in frame.columns]
    lines = [
        "| " + " | ".join(columns) + " |",
        "| " + " | ".join("---" for _ in columns) + " |",
    ]
    for row in frame.itertuples(index=False):
        lines.append("| " + " | ".join(_format_value(v) for v in row) + " |")
    return "\n".join(lines)


def render(finding: Finding, con: duckdb.DuckDBPyConnection, generated_at: str,
           database: str) -> str:
    result = con.execute(finding.sql).fetchdf()
    summary = con.execute(finding.summary_sql).fetchdf() if finding.summary_sql else None
    command = f"python scripts/analytics.py --finding {finding.finding_id}"
    parts = [
        f"# {finding.title}",
        "",
        f"> Generated {generated_at} from `{database}`.",
        f"> Reproduce: `{command}`.",
        "",
        "## Question",
        "",
        finding.question,
        "",
        "## Metric definition",
        "",
        finding.metric_definition,
        "",
        "## Source datasets",
        "",
        finding.source_datasets,
        "",
        "## Transformation models",
        "",
        finding.transformation_models,
        "",
        "## Filters",
        "",
        finding.filters,
        "",
        "## Observation period",
        "",
        finding.observation_period,
        "",
        "## Methodology",
        "",
        finding.methodology,
        "",
    ]
    if summary is not None:
        parts += [f"## {finding.summary_label or 'Summary'}", "", to_markdown(summary), ""]
    parts += [
        "## Results",
        "",
        to_markdown(result),
        "",
        f"**Rows returned:** {len(result):,}",
        "",
        "## Limitations",
        "",
        finding.limitations,
        "",
        "## Reproduction command",
        "",
        "```bash",
        command,
        "```",
        "",
    ]
    return "\n".join(parts)


def main(argv: list[str] | None = None) -> int:
    settings = get_settings()
    parser = argparse.ArgumentParser(description="Reproducible analytical reports")
    parser.add_argument("--database", default=str(settings.warehouse))
    parser.add_argument("--out-dir", default=str(settings.project_root / "docs" / "reports"))
    parser.add_argument("--finding", default="all",
                        help="Finding id, comma-separated ids, or 'all'")
    parser.add_argument("--list", action="store_true", help="List finding ids and exit")
    args = parser.parse_args(argv)

    if args.list:
        for finding in FINDINGS:
            print(f"{finding.finding_id:28s} {finding.title}")
        return 0

    database = Path(args.database)
    if not database.exists():
        raise SystemExit(f"Warehouse not found: {database}")
    requested = {f.finding_id for f in FINDINGS} if args.finding == "all" else {
        item.strip() for item in args.finding.split(",") if item.strip()
    }
    unknown = requested - {f.finding_id for f in FINDINGS}
    if unknown:
        raise SystemExit(f"Unknown finding(s): {', '.join(sorted(unknown))}")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    generated_at = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    try:
        display_path = database.resolve().relative_to(settings.project_root)
    except ValueError:
        display_path = database
    con = duckdb.connect(str(database), read_only=True)
    written = []
    try:
        for finding in FINDINGS:
            if finding.finding_id not in requested:
                continue
            markdown = render(finding, con, generated_at, display_path.as_posix())
            path = out_dir / f"{finding.finding_id}.md"
            path.write_text(markdown, encoding="utf-8")
            written.append(path)
    finally:
        con.close()

    index = ["# Analytical Reports", "",
             f"> Generated {generated_at}. Each report is reproducible from the warehouse.", ""]
    for finding in FINDINGS:
        if finding.finding_id in requested:
            index.append(f"- [{finding.title}]({finding.finding_id}.md) -- `{finding.finding_id}`")
    (out_dir / "README.md").write_text("\n".join(index) + "\n", encoding="utf-8")
    for path in written:
        print(f"Wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
