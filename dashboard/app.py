"""Interactive dashboard for the AI and technology job market analysis.

Run with:
    streamlit run dashboard/app.py

The dashboard reads only the Gold layer of the DuckDB warehouse. Filters are
applied in pandas because every Gold table is small enough (tens of thousands
of rows) to hold in memory.
"""

from __future__ import annotations

import os
from pathlib import Path

import duckdb
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "data" / "warehouse" / "tech_jobs.duckdb"
DB_PATH = Path(os.environ.get("DUCKDB_PATH", DEFAULT_DB))

GOLD_TABLES = [
    "mart_role_ai_exposure",
    "mart_country_comparison",
    "mart_skill_trends",
    "mart_salary_benchmarks",
    "mart_posting_trends",
    "mart_displacement_risk",
    "mart_ai_skill_adoption",
    "mart_mexico_vs_us",
    "mart_executive_kpis",
    "mart_data_quality",
    "mart_posting_forecast",
    "mart_role_momentum",
    "mart_industry_wage_index",
    "mart_salary_evolution",
    "fct_role_demand",
    "fct_skill_demand",
    "fct_salary_observations",
    "fct_labor_market_monthly",
    "fct_country_occupation",
    "fct_industry_ai_exposure",
    "fct_country_context",
    "dim_role",
    "dim_country",
    "dim_skill",
    "dim_industry",
    "dim_data_source",
]

PALETTE = px.colors.qualitative.Safe


@st.cache_data(show_spinner=False)
def load_table(table: str, db_path: str, mtime: float) -> pd.DataFrame:
    """Load one Gold table. mtime is part of the cache key so a rebuilt
    warehouse invalidates cached data."""
    del mtime
    con = duckdb.connect(db_path, read_only=True)
    try:
        return con.execute(f"select * from main_gold.{table}").fetchdf()
    finally:
        con.close()


@st.cache_data(show_spinner=False)
def load_obs_table(table: str, db_path: str, mtime: float) -> pd.DataFrame:
    """Load one observability table. mtime invalidates the cache on new runs."""
    del mtime
    con = duckdb.connect(db_path, read_only=True)
    try:
        return con.execute(f"select * from observability.{table}").fetchdf()
    finally:
        con.close()


def get_obs_data(table: str) -> pd.DataFrame:
    """Observability data is optional: a fresh warehouse has no history yet."""
    if not DB_PATH.exists():
        return pd.DataFrame()
    try:
        return load_obs_table(table, str(DB_PATH), DB_PATH.stat().st_mtime)
    except Exception:
        return pd.DataFrame()


def get_data(table: str, optional: bool = False) -> pd.DataFrame:
    if not DB_PATH.exists():
        return pd.DataFrame()
    try:
        return load_table(table, str(DB_PATH), DB_PATH.stat().st_mtime)
    except Exception:
        if optional:
            return pd.DataFrame()
        raise


def fmt_int(value: float | None) -> str:
    if value is None or pd.isna(value):
        return "n/a"
    return f"{int(round(value)):,}"


def fmt_pct(value: float | None, digits: int = 1) -> str:
    if value is None or pd.isna(value):
        return "n/a"
    return f"{value * 100:.{digits}f}%"


def fmt_usd(value: float | None) -> str:
    if value is None or pd.isna(value):
        return "n/a"
    return f"${value:,.0f}"


def kpi_value(kpis: pd.DataFrame, key: str) -> str:
    row = kpis.loc[kpis["metric_key"] == key]
    if row.empty:
        return "n/a"
    text = row.iloc[0]["metric_text"]
    return str(text) if pd.notna(text) else "n/a"


def empty_chart(message: str = "No data for the current filters.") -> None:
    st.info(message)


def line_chart(df: pd.DataFrame, x: str, y: str, color: str, title: str) -> None:
    if df.empty:
        empty_chart()
        return
    fig = px.line(df, x=x, y=y, color=color, markers=False, title=title,
                  color_discrete_sequence=PALETTE)
    fig.update_layout(legend_title_text="", margin=dict(l=10, r=10, t=50, b=10))
    st.plotly_chart(fig, width='stretch')


def bar_chart(df: pd.DataFrame, x: str, y: str, title: str, orientation: str = "h",
              color: str | None = None, text: str | None = None) -> None:
    if df.empty:
        empty_chart()
        return
    fig = px.bar(df, x=x, y=y, orientation=orientation, title=title,
                 color=color, text=text, color_discrete_sequence=PALETTE)
    fig.update_layout(margin=dict(l=10, r=10, t=50, b=10), showlegend=False)
    st.plotly_chart(fig, width='stretch')


def main() -> None:
    st.set_page_config(page_title="AI and the Technology Job Market",
                       page_icon="🤖", layout="wide")

    if not DB_PATH.exists():
        st.error(
            f"Warehouse not found at {DB_PATH}. Run the pipeline and `dbt build` first."
        )
        st.stop()

    roles = get_data("dim_role")
    countries = get_data("dim_country")
    skills = get_data("dim_skill")
    industries = get_data("dim_industry")
    exposure = get_data("mart_role_ai_exposure")
    country_mart = get_data("mart_country_comparison")
    skill_trends = get_data("mart_skill_trends")
    salaries = get_data("mart_salary_benchmarks")
    salary_obs = get_data("fct_salary_observations")
    posting_trends = get_data("mart_posting_trends")
    role_demand = get_data("fct_role_demand")
    labor = get_data("fct_labor_market_monthly")
    mexico_us = get_data("mart_mexico_vs_us")
    kpis = get_data("mart_executive_kpis")
    quality = get_data("mart_data_quality")
    sources = get_data("dim_data_source")
    industry_exposure = get_data("fct_industry_ai_exposure")
    country_occupation = get_data("fct_country_occupation")
    ai_adoption = get_data("mart_ai_skill_adoption")
    skill_pairs = get_data("mart_skill_cooccurrence")
    skill_salary = get_data("mart_skill_salary")
    skill_matrix = get_data("mart_skill_role_matrix")
    skill_momentum = get_data("mart_skill_momentum")
    demand_vs_employment = get_data("mart_role_demand_vs_employment")
    country_indicators = get_data("mart_country_indicator_context")
    country_readiness = get_data("mart_country_tech_readiness")
    source_scorecard = get_data("mart_source_quality_scorecard")
    posting_duplicates = get_data("mart_posting_duplicates")
    country_source = get_data("mart_country_source_coverage")
    obs_runs = get_obs_data("pipeline_runs")
    obs_datasets = get_obs_data("dataset_metrics")
    obs_sources = get_obs_data("source_health")
    obs_anomalies = get_obs_data("anomalies")
    obs_quality = get_obs_data("quality_by_run")
    obs_quality_results = get_obs_data("quality_results")
    obs_source_events = get_obs_data("source_events")
    forecasts = get_data("mart_posting_forecast", optional=True)
    momentum = get_data("mart_role_momentum")
    wage_index = get_data("mart_industry_wage_index")
    salary_evolution = get_data("mart_salary_evolution")

    st.title("AI and the Technology Job Market")
    st.caption(
        "Evidence from BLS, O*NET, Eloundou et al., Felten et al., World Bank, "
        "ILOSTAT, INEGI ENOE and public job postings. "
        "AI exposure is not the same as job loss."
    )

    # ------------------------------------------------------------------ filters
    with st.sidebar:
        st.header("Filters")
        country_options = sorted(countries["country_code"].tolist())
        selected_countries = st.multiselect(
            "Country", country_options,
            default=[c for c in ["US", "MX"] if c in country_options],
            help="Filters demand, salary, skill and country views.",
        )
        role_options = roles.loc[roles["is_tech"], "role_id"].tolist()
        selected_roles = st.multiselect("Occupation (role)", role_options, default=role_options)
        skill_options = skills["skill_id"].tolist()
        default_skills = [s for s in ["python", "sql", "llm", "machine_learning", "cloud"]
                          if s in skill_options][:3]
        selected_skills = st.multiselect("Skill", skill_options, default=default_skills)
        industry_options = industries["industry_key"].tolist()
        selected_industries = st.multiselect(
            "Industry", industry_options, default=[],
            help="Industry exposure uses Felten AIOE by NAICS; postings do not carry NAICS.",
        )
        all_years = sorted(pd.to_datetime(posting_trends["posted_month"]).dt.year.dropna().unique())
        if all_years:
            year_range = st.slider("Time period", int(min(all_years)), int(max(all_years)),
                                  (int(min(all_years)), int(max(all_years))))
        else:
            year_range = (2019, 2026)
        st.divider()
        snapshot_date = kpi_value(kpis, "data_snapshot_date")
        failed_checks = int((quality["status"] == "fail").sum()) if not quality.empty else 0
        st.caption(
            f"Snapshot: {snapshot_date}  \n"
            f"Data quality: {failed_checks} failed checks  \n"
            "Sources: BLS OEWS/Projections/CES/JOLTS, O*NET 29.3, Eloundou et al. (2023), "
            "Felten et al. (2021), World Bank, ILOSTAT, INEGI ENOE 2026 Q2, "
            "Remotive, Arbeitnow, Remote OK and Hacker News Who is Hiring."
        )

    def in_range(df: pd.DataFrame, column: str = "posted_month") -> pd.DataFrame:
        if df.empty or column not in df:
            return df
        years = pd.to_datetime(df[column]).dt.year
        return df[(years >= year_range[0]) & (years <= year_range[1])]

    def role_filter(df: pd.DataFrame) -> pd.DataFrame:
        if df.empty or "role_key" not in df:
            return df
        return df[df["role_key"].isin(selected_roles)]

    def country_filter(df: pd.DataFrame) -> pd.DataFrame:
        if df.empty or "country_key" not in df:
            return df
        return df[df["country_key"].isin(selected_countries)]

    exposure_f = exposure[exposure["role_id"].isin(selected_roles)]
    country_f = country_mart[country_mart["country_code"].isin(selected_countries)]
    posting_f = in_range(country_filter(role_filter(posting_trends)))
    skill_f = in_range(country_filter(role_filter(skill_trends)))
    skill_f = skill_f[skill_f["skill_key"].isin(selected_skills)]
    salary_f = in_range(country_filter(role_filter(salary_obs)))
    salary_f = salary_f[salary_f["is_plausible"]] if "is_plausible" in salary_f else salary_f
    role_demand_f = in_range(country_filter(role_filter(role_demand)))

    # ------------------------------------------------------------- overview tab
    tab_overview, tab_exposure, tab_demand, tab_skills, tab_salary, tab_country, tab_outlook, tab_operations, tab_quality = st.tabs(
        ["Overview", "AI exposure", "Demand & outlook", "Skills", "Salaries",
         "Countries", "Outlook", "Operations", "Data quality"]
    )

    with tab_overview:
        st.subheader("Technology job market overview")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Tech postings, last 12 months",
                  kpi_value(kpis, "tech_postings_last_12m"),
                  kpi_value(kpis, "tech_postings_yoy_growth") + " YoY")
        c2.metric("Median tech salary (explicit)",
                  kpi_value(kpis, "median_tech_salary_usd"))
        c3.metric("US tech employment (measured roles)",
                  kpi_value(kpis, "us_primary_tech_employment"))
        c4.metric("Median role AI exposure",
                  kpi_value(kpis, "median_role_ai_exposure"))

        st.markdown(
            "**How to read this dashboard.** Exposure measures how much of an "
            "occupation's task content could be affected by AI. Automation and "
            "augmentation are separate indices: the same occupation can lose "
            "some tasks and gain value in others. Projections come from BLS and "
            "are scenarios, not forecasts."
        )

        if not posting_f.empty:
            monthly = (posting_f.groupby("posted_month", as_index=False)["postings"].sum()
                       .sort_values("posted_month"))
            line_chart(monthly, "posted_month", "postings", "postings",
                       "Technology postings per month (selected filters)")

        st.subheader("AI exposure ranking by technology occupation")
        rank = (exposure_f.dropna(subset=["overall_exposure_index"])
                .sort_values("overall_exposure_index", ascending=True))
        if not rank.empty:
            fig = px.bar(
                rank, x="overall_exposure_index", y="role_name", orientation="h",
                color="exposure_band", text=rank["overall_exposure_index"].round(2),
                title="Blended AI exposure index (0-1)",
                color_discrete_sequence=PALETTE,
            )
            fig.update_layout(xaxis_range=[0, 1], margin=dict(l=10, r=10, t=50, b=10),
                              legend_title_text="Band")
            st.plotly_chart(fig, width='stretch')

        st.subheader("Automation vs augmentation matrix")
        matrix = exposure_f.dropna(subset=["automation_index", "augmentation_index"])
        if not matrix.empty:
            fig = px.scatter(
                matrix, x="automation_index", y="augmentation_index",
                hover_name="role_name", color="pressure_tier",
                size=matrix["postings_last_12_months"].fillna(1).clip(lower=1),
                title="Each bubble is a technology role; size is posting volume",
                color_discrete_sequence=PALETTE,
            )
            fig.add_vline(x=0.65, line_dash="dot", line_color="grey")
            fig.add_hline(y=0.65, line_dash="dot", line_color="grey")
            fig.update_xaxes(range=[0.4, 0.85], title="Automation index")
            fig.update_yaxes(range=[0.4, 0.9], title="Augmentation index")
            fig.update_layout(margin=dict(l=10, r=10, t=50, b=10), legend_title_text="")
            st.plotly_chart(fig, width='stretch')

    # ------------------------------------------------------------- exposure tab
    with tab_exposure:
        st.subheader("AI exposure by role")
        cols = ["role_name", "overall_exposure_index", "automation_index",
                "augmentation_index", "human_judgment_index", "exposure_band",
                "pressure_tier"]
        st.dataframe(exposure_f[cols].sort_values("overall_exposure_index", ascending=False),
                     width='stretch', hide_index=True)
        st.download_button(
            "Download exposure CSV",
            exposure_f[cols].to_csv(index=False).encode("utf-8"),
            file_name="role_ai_exposure.csv",
            mime="text/csv",
        )

        st.subheader("Automation, augmentation and human judgment")
        melted = exposure_f.melt(
            id_vars=["role_name"],
            value_vars=["automation_index", "augmentation_index", "human_judgment_index"],
            var_name="index", value_name="value",
        ).dropna()
        if not melted.empty:
            fig = px.bar(melted, x="role_name", y="value", color="index",
                         barmode="group", title="Index comparison (0-1)",
                         color_discrete_sequence=PALETTE)
            fig.update_layout(margin=dict(l=10, r=10, t=50, b=10), xaxis_tickangle=-35)
            st.plotly_chart(fig, width='stretch')
            st.download_button(
                "Download role demand CSV",
                role_demand_f.to_csv(index=False).encode("utf-8"),
                file_name="role_demand.csv",
                mime="text/csv",
            )

        st.subheader("Occupation-level detail")
        occ = get_data("fct_occupation_employment")
        if not occ.empty:
            tech = occ[occ["is_tech_soc"]].dropna(subset=["oews_annual_median_wage"])
            fig = px.scatter(
                tech, x="oews_annual_median_wage", y="projected_change_pct",
                hover_name="occupation_title", size="oews_employment_2025",
                title="Official wage vs projected 2025-2035 change (tech SOCs)",
                color_discrete_sequence=PALETTE,
            )
            fig.update_layout(margin=dict(l=10, r=10, t=50, b=10))
            st.plotly_chart(fig, width='stretch')

    # --------------------------------------------------------------- demand tab
    with tab_demand:
        st.subheader("Job demand evolution over time")
        if not posting_f.empty:
            role_month = (posting_f.groupby(["posted_month", "role_key"], as_index=False)["postings"].sum())
            line_chart(role_month, "posted_month", "postings", "role_key",
                       "Postings per month by role")
        st.subheader("Technology occupation growth forecast")
        forecast = roles[roles["is_tech"] & roles["role_id"].isin(selected_roles)]
        forecast = forecast.dropna(subset=["projected_change_pct"]).sort_values("projected_change_pct")
        if not forecast.empty:
            fig = px.bar(
                forecast, x="projected_change_pct", y="role_name", orientation="h",
                title="BLS projected employment change, 2025-2035 (%)",
                color="projected_change_pct", color_continuous_scale="RdYlGn",
                color_continuous_midpoint=0,
            )
            fig.update_layout(margin=dict(l=10, r=10, t=50, b=10), coloraxis_showscale=False)
            st.plotly_chart(fig, width='stretch')

        st.subheader("Posting demand vs official employment")
        if not demand_vs_employment.empty:
            compare = demand_vs_employment.dropna(subset=["employment_share", "posting_share"])
            if not compare.empty:
                limit = max(compare["employment_share"].max(), compare["posting_share"].max()) * 1.05
                fig = px.scatter(
                    compare, x="employment_share", y="posting_share",
                    hover_name="role_name", text="role_id",
                    size=compare["postings_last_12m"].fillna(1).clip(lower=1),
                    title="Above the diagonal: more posting demand than employment share",
                    color="demand_concentration", color_continuous_scale="RdYlGn",
                    color_continuous_midpoint=1,
                )
                fig.add_shape(type="line", x0=0, y0=0, x1=limit, y1=limit,
                              line=dict(dash="dot", color="grey"))
                fig.update_xaxes(range=[0, limit], title="Share of official technology employment")
                fig.update_yaxes(range=[0, limit], title="Share of technology postings")
                fig.update_layout(margin=dict(l=10, r=10, t=50, b=10))
                st.plotly_chart(fig, width='stretch')
                st.dataframe(
                    demand_vs_employment[[
                        "role_name", "official_employment_2025", "postings_last_12m",
                        "postings_per_1000_workers", "demand_concentration",
                    ]].sort_values("demand_concentration", ascending=False),
                    width='stretch', hide_index=True,
                )
                st.caption(
                    "Posting shares come from a biased sample; roles without a dedicated SOC "
                    "have no official employment share and are excluded from the chart."
                )

        st.subheader("Technology industry employment (CES)")
        if not labor.empty:
            info = labor[labor["industry_name"].str.contains("Information", na=False)]
            if not info.empty:
                monthly_info = (info.groupby("period_date", as_index=False)["value"].sum()
                                .sort_values("period_date"))
                line_chart(monthly_info, "period_date", "value", "value",
                           "Information sector employees (thousands)")
            else:
                empty_chart("No Information-sector series in the warehouse.")

    # --------------------------------------------------------------- skills tab
    with tab_skills:
        st.subheader("Skills demand evolution")
        if not skill_f.empty:
            skill_month = (skill_f.groupby(["posted_month", "skill_name"], as_index=False)["postings_with_skill"].sum())
            line_chart(skill_month, "posted_month", "postings_with_skill", "skill_name",
                       "Postings mentioning each skill")

        st.subheader("Emerging and declining skills")
        if not skill_f.empty:
            agg = (skill_f.groupby(["skill_key", "skill_name", "posted_month"], as_index=False)
                   ["postings_with_skill"].sum())
            agg = agg.sort_values(["skill_key", "posted_month"])
            agg["yoy_growth"] = (agg.groupby("skill_key")["postings_with_skill"]
                                 .transform(lambda s: s / s.shift(12) - 1))
            latest_month = agg["posted_month"].max()
            snapshot = agg[agg["posted_month"] == latest_month].dropna(subset=["yoy_growth"])
            snapshot = snapshot[snapshot["postings_with_skill"] >= 20]
            if not snapshot.empty:
                snapshot = snapshot.sort_values("yoy_growth")
                top = pd.concat([snapshot.head(10), snapshot.tail(10)]).drop_duplicates("skill_key")
                fig = px.bar(
                    top, x="yoy_growth", y="skill_name", orientation="h",
                    title=f"Year-over-year posting growth by skill ({pd.Timestamp(latest_month):%Y-%m})",
                    color="yoy_growth", color_continuous_scale="RdYlGn",
                    color_continuous_midpoint=0,
                )
                fig.update_layout(margin=dict(l=10, r=10, t=50, b=10), coloraxis_showscale=False)
                st.plotly_chart(fig, width='stretch')

        st.subheader("Skill penetration by role")
        if not skill_matrix.empty:
            matrix = skill_matrix
            if selected_skills:
                matrix = matrix[matrix["skill_id"].isin(selected_skills)]
            else:
                top_ids = (matrix.groupby("skill_id")["postings_with_skill"].sum()
                           .sort_values(ascending=False).head(12).index)
                matrix = matrix[matrix["skill_id"].isin(top_ids)]
            if not matrix.empty:
                pivot = matrix.pivot_table(index="role_name", columns="skill_name",
                                           values="penetration", aggfunc="max")
                fig = go.Figure(go.Heatmap(
                    z=pivot.to_numpy(),
                    x=pivot.columns.tolist(),
                    y=pivot.index.tolist(),
                    colorscale="Blues",
                    colorbar=dict(title="Share of role postings"),
                    hovertemplate="%{y}<br>%{x}: %{z:.1%}<extra></extra>",
                ))
                fig.update_layout(title="How often each skill appears within a role",
                                  margin=dict(l=10, r=10, t=50, b=10),
                                  height=520)
                st.plotly_chart(fig, width='stretch')

        st.subheader("Skill combinations")
        if not skill_pairs.empty:
            pairs = skill_pairs
            if selected_skills:
                pairs = pairs[
                    pairs["skill_a"].isin(selected_skills) | pairs["skill_b"].isin(selected_skills)
                ]
            pairs = pairs[pairs["support"] >= 0.005].sort_values("lift", ascending=False).head(15)
            if not pairs.empty:
                fig = px.bar(
                    pairs.sort_values("lift"), x="lift", y=pairs.sort_values("lift").apply(
                        lambda row: f"{row['skill_a_name']} + {row['skill_b_name']}", axis=1),
                    orientation="h", title="Pairs that co-occur more than independence predicts",
                    color="lift", color_continuous_scale="Teal",
                    hover_data={"n_pairs": True, "support": ":.2%"},
                )
                fig.update_layout(margin=dict(l=10, r=10, t=50, b=10), coloraxis_showscale=False,
                                  yaxis_title="")
                st.plotly_chart(fig, width='stretch')
                st.caption(
                    "Lift = observed pair share / (share A x share B). Minimum 20 postings "
                    "and 0.5% support. Association, not causation."
                )

        st.subheader("Skill and salary associations")
        if not skill_salary.empty:
            salary_skills = skill_salary
            if selected_skills:
                salary_skills = salary_skills[salary_skills["skill_id"].isin(selected_skills)]
            salary_skills = salary_skills.sort_values("median_salary_usd", ascending=False)
            if not salary_skills.empty:
                fig = px.bar(
                    salary_skills, x="skill_name", y="median_salary_usd",
                    color="is_reliable", color_discrete_sequence=PALETTE,
                    error_y=salary_skills["p75_salary_usd"] - salary_skills["median_salary_usd"],
                    error_y_minus=salary_skills["median_salary_usd"] - salary_skills["p25_salary_usd"],
                    title="Median explicit salary for postings mentioning each skill (USD)",
                )
                fig.update_layout(margin=dict(l=10, r=10, t=50, b=10), xaxis_tickangle=-35,
                                  yaxis_title="USD per year", legend_title_text=">= 50 obs")
                st.plotly_chart(fig, width='stretch')
            st.caption(
                "Descriptive only: samples overlap, and medians are not adjusted for role, "
                "seniority or country. Error bars are the interquartile range."
            )
            with st.expander("All skills with at least 20 salary observations"):
                st.dataframe(
                    skill_salary[["skill_name", "category", "n_observations",
                                  "median_salary_usd", "premium_vs_all", "is_reliable"]]
                    .sort_values("median_salary_usd", ascending=False),
                    width='stretch', hide_index=True,
                )

        st.subheader("Source-adjusted skill momentum")
        if not skill_momentum.empty:
            latest_year = int(skill_momentum["year"].max())
            snap = skill_momentum[
                (skill_momentum["year"] == latest_year) & skill_momentum["is_reliable"]
            ].dropna(subset=["change_3y"])
            if not snap.empty:
                snap = snap.sort_values("change_3y")
                selected = pd.concat([snap.head(8), snap.tail(8)]).drop_duplicates("skill_id")
                fig = px.bar(
                    selected, x="change_3y", y="skill_name", orientation="h",
                    title=f"3-year change in skill penetration, {latest_year} (single-source, reliable skills)",
                    color="change_3y", color_continuous_scale="RdYlGn",
                    color_continuous_midpoint=0,
                )
                fig.update_layout(margin=dict(l=10, r=10, t=50, b=10),
                                  coloraxis_showscale=False)
                st.plotly_chart(fig, width='stretch')
                st.caption(
                    "Computed on one posting source to hold source composition constant. "
                    "Skill mentions are not proficiency, and small bases are excluded."
                )

        st.subheader("AI skill adoption")
        if not ai_adoption.empty:
            country_ai = ai_adoption[ai_adoption["country_key"].isin(selected_countries)]
            if not country_ai.empty:
                line_chart(country_ai, "year", "ai_skill_posting_share", "country_key",
                           "Share of tech postings mentioning an AI skill")

    # -------------------------------------------------------------- salary tab
    with tab_salary:
        st.subheader("Salary comparison by occupation")
        if not salary_f.empty:
            fig = px.box(
                salary_f, x="role_key", y="annual_salary_midpoint_usd",
                title="Explicit annual salary by role (USD, plausible values)",
                color_discrete_sequence=PALETTE,
            )
            fig.update_layout(margin=dict(l=10, r=10, t=50, b=10), xaxis_tickangle=-35,
                              yaxis_title="USD per year")
            st.plotly_chart(fig, width='stretch')
            st.download_button(
                "Download salary observations CSV",
                salary_f.to_csv(index=False).encode("utf-8"),
                file_name="salary_observations.csv",
                mime="text/csv",
            )

        st.subheader("Salary benchmarks")
        if not salaries.empty:
            bench = salaries[salaries["role_key"].isin(selected_roles)]
            if not country_f.empty:
                bench = bench[bench["country_key"].isin(selected_countries)]
            bench = bench.sort_values("observations", ascending=False).head(25)
            st.dataframe(bench, width='stretch', hide_index=True)

        st.subheader("Salary evolution by role")
        if not salary_evolution.empty:
            evolution = salary_evolution[
                salary_evolution["role_key"].isin(selected_roles)
                & (salary_evolution["observations"] >= 20)
            ]
            line_chart(evolution, "salary_year", "median_salary_usd", "role_key",
                       "Median explicit salary by year (roles with >= 20 observations)")

        st.caption(
            "Only postings with an explicit salary are shown. This subset is not "
            "representative: salary disclosure varies by source, seniority and country."
        )

    # ------------------------------------------------------------- country tab
    with tab_country:
        st.subheader("Country comparison")
        if not country_f.empty:
            show = country_f[["country_code", "tech_postings_last_12_months",
                              "tech_posting_share", "median_salary_usd",
                              "posting_weighted_ai_exposure", "professional_employment_share"]]
            st.dataframe(show, width='stretch', hide_index=True)

            metric = st.selectbox(
                "Compare countries by",
                ["tech_postings_last_12_months", "tech_posting_share", "median_salary_usd",
                 "posting_weighted_ai_exposure", "professional_employment_share"],
            )
            fig = px.bar(country_f, x="country_code", y=metric, title=metric,
                         color="country_code", color_discrete_sequence=PALETTE)
            fig.update_layout(margin=dict(l=10, r=10, t=50, b=10), showlegend=False)
            st.plotly_chart(fig, width='stretch')

        st.subheader("United States vs Mexico")
        if not mexico_us.empty:
            st.dataframe(mexico_us, width='stretch', hide_index=True)

        st.subheader("Technology readiness and human capital")
        if not country_readiness.empty:
            readiness = country_readiness[
                country_readiness["country_key"].isin(selected_countries)
            ]
            bar_chart(readiness.sort_values("tech_readiness_score"),
                      "tech_readiness_score", "country_key",
                      "Heuristic tech-readiness score (equal-weight percentile)",
                      orientation="h")
            st.dataframe(
                readiness[["country_key", "rd_expenditure_pct_gdp", "researchers_per_million",
                           "tertiary_enrollment_pct", "internet_users_pct", "broadband_per_100",
                           "high_tech_exports_pct", "component_count", "tech_readiness_score",
                           "tech_readiness_rank"]].sort_values("tech_readiness_rank"),
                width='stretch', hide_index=True,
            )
            st.caption(
                "Equal-weight percentile index across six countries. It is a descriptive "
                "ranking, not an official index; small rank differences are not meaningful."
            )
        if not country_indicators.empty:
            available = country_indicators[
                country_indicators["country_key"].isin(selected_countries)
            ]
            if not available.empty:
                indicator_name = st.selectbox(
                    "World Bank indicator", sorted(available["indicator_name"].unique())
                )
                subset = available[available["indicator_name"] == indicator_name].sort_values(
                    "value", ascending=False
                )
                st.dataframe(subset[["country_key", "year", "value", "rank_desc", "ratio_to_us"]],
                             width='stretch', hide_index=True)
                st.caption("Latest available year per country. ratio_to_us compares with the US in the same year.")

        st.subheader("Industry AI exposure")
        ind = industry_exposure
        if selected_industries:
            ind = ind[ind["industry_key"].isin(selected_industries)]
        if not ind.empty:
            top = ind.sort_values("ai_exposure_index", ascending=False).head(20)
            bar_chart(top, "ai_exposure_index", "industry_name", "Top industries by AIOE",
                      orientation="h")
        else:
            empty_chart("Select an industry in the sidebar to filter this view.")

        st.subheader("Occupational structure (ILOSTAT, ISCO-08)")
        if not country_occupation.empty:
            prof = country_occupation[
                (country_occupation["occupation_group"] == "OCU_ISCO08_2")
                & (country_occupation["country_key"].isin(selected_countries))
            ]
            latest = prof.sort_values("year").groupby("country_key", as_index=False).tail(1)
            bar_chart(latest, "country_key", "employment_share",
                      "Professional occupations as share of employment", orientation="v")

    # -------------------------------------------------------------- outlook tab
    with tab_outlook:
        st.subheader("12-month posting forecast")
        st.caption(
            "Backtested statistical extrapolation of Hacker News posting counts. "
            "It is not a labour-market forecast; the backtest error is shown."
        )
        if not forecasts.empty:
            total_fc = forecasts[forecasts["series_type"] == "total"]
            if not total_fc.empty:
                history = total_fc[total_fc["actual"].notna()]
                future = total_fc[total_fc["forecast"].notna()]
                fig = go.Figure()
                fig.add_trace(go.Scatter(x=history["month"], y=history["actual"],
                                         mode="lines", name="Actual"))
                if not future.empty:
                    fig.add_trace(go.Scatter(
                        x=future["month"], y=future["upper_95"], mode="lines",
                        line=dict(width=0), showlegend=False, hoverinfo="skip",
                    ))
                    fig.add_trace(go.Scatter(
                        x=future["month"], y=future["lower_95"], mode="lines",
                        fill="tonexty", line=dict(width=0), name="95% interval",
                        hoverinfo="skip",
                    ))
                    fig.add_trace(go.Scatter(x=future["month"], y=future["forecast"],
                                             mode="lines", name="Forecast"))
                fig.update_layout(title="Technology postings per month",
                                  margin=dict(l=10, r=10, t=50, b=10),
                                  legend_title_text="")
                st.plotly_chart(fig, width='stretch')
                method = total_fc["method"].dropna()
                mape = total_fc["backtest_mape"].dropna()
                if not method.empty:
                    st.caption(
                        f"Selected method: {method.iloc[0]} · "
                        f"backtest MAPE: {mape.iloc[0]:.1%}" if not mape.empty else
                        f"Selected method: {method.iloc[0]}"
                    )

            st.subheader("Skill forecast, 12 months ahead")
            skill_fc = forecasts[forecasts["series_type"] == "skill"]
            if not skill_fc.empty:
                last_actual = (skill_fc[skill_fc["actual"].notna()]
                               .sort_values("month").groupby("series_name").tail(1))
                last_forecast = (skill_fc[skill_fc["forecast"].notna()]
                                 .sort_values("month").groupby("series_name").tail(1))
                merged = last_actual[["series_name", "actual"]].merge(
                    last_forecast[["series_name", "forecast", "lower_95", "upper_95"]],
                    on="series_name", how="inner",
                )
                merged["change"] = merged["forecast"] / merged["actual"].replace(0, pd.NA) - 1
                merged = merged.dropna(subset=["change"]).sort_values("change")
                if not merged.empty:
                    fig = px.bar(
                        merged, x="change", y="series_name", orientation="h",
                        title="Expected change vs last observed month",
                        color="change", color_continuous_scale="RdYlGn",
                        color_continuous_midpoint=0,
                    )
                    fig.update_layout(margin=dict(l=10, r=10, t=50, b=10),
                                      coloraxis_showscale=False)
                    st.plotly_chart(fig, width='stretch')

        st.subheader("Role momentum")
        if not momentum.empty:
            scatter = momentum.dropna(subset=["posting_change", "projected_change_pct"])
            fig = px.scatter(
                scatter, x="posting_change", y="projected_change_pct",
                color="momentum_quadrant", hover_name="role_name",
                size=scatter["postings_last_12m"].fillna(1).clip(lower=1),
                title="Observed posting change vs BLS projected change",
                color_discrete_sequence=PALETTE,
            )
            fig.add_vline(x=0, line_dash="dot", line_color="grey")
            fig.add_hline(y=0, line_dash="dot", line_color="grey")
            fig.update_layout(margin=dict(l=10, r=10, t=50, b=10), legend_title_text="")
            st.plotly_chart(fig, width='stretch')
            st.dataframe(
                momentum[["role_name", "postings_last_12m", "posting_change",
                          "projected_change_pct", "momentum_score", "momentum_quadrant"]],
                width='stretch', hide_index=True,
            )

        st.subheader("Industry wage index")
        if not wage_index.empty:
            line_chart(wage_index, "period_date", "wage_index", "industry_name",
                       "Average hourly earnings (first month = 100)")

    # ---------------------------------------------------------- operations tab
    with tab_operations:
        st.subheader("Pipeline operations")
        now = pd.Timestamp.now(tz="UTC").tz_localize(None)
        if obs_runs.empty:
            st.info(
                "No observability history yet. Run the pipeline (observability is recorded "
                "by default) or import existing artifacts with `python scripts/obs.py "
                "collect-manifest` and `collect-dbt`."
            )
        else:
            runs = obs_runs.copy()
            for column in ("started_at", "completed_at"):
                runs[column] = pd.to_datetime(runs[column], errors="coerce")
            successes = int((runs["execution_status"] == "success").sum())
            failures = int((runs["execution_status"] == "failed").sum())
            total_runs = len(runs)
            active = obs_anomalies.copy()
            if not active.empty:
                active["detected_at"] = pd.to_datetime(active["detected_at"], errors="coerce")
                active = active[active["detected_at"] >= now - pd.Timedelta(days=14)]
            critical = int((active["severity"] == "critical").sum()) if not active.empty else 0
            warnings = int((active["severity"] == "warning").sum()) if not active.empty else 0
            stale = 0
            if not obs_datasets.empty:
                latest = (obs_datasets.sort_values("recorded_at")
                          .groupby(["source_name", "dataset_name"], as_index=False).tail(1))
                written = pd.to_datetime(latest["written_at"], errors="coerce")
                stale = int(((now - written).dt.total_seconds() / 3600 > 48).sum())
            failed_checks = int((obs_quality["failed"].fillna(0) > 0).sum()) if not obs_quality.empty else 0

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Runs recorded", total_runs, f"{failures} failed")
            c2.metric("Success rate", fmt_pct(successes / total_runs) if total_runs else "n/a",
                      f"{successes}/{total_runs}", delta_color="off")
            c3.metric("Active anomalies (14d)", critical + warnings,
                      f"{critical} critical / {warnings} warning", delta_color="off")
            c4.metric("Stale datasets (>48h)", stale,
                      f"{failed_checks} dbt runs with failures", delta_color="off")
            st.caption(
                "Rates are shown with their numerator and denominator. With a handful of "
                "runs, a percentage alone would be misleading."
            )

            st.subheader("Execution history")
            display = runs.sort_values("started_at", ascending=False)[[
                "run_id", "pipeline_name", "execution_status", "started_at",
                "duration_seconds", "execution_environment", "sources_attempted",
                "sources_failed", "rows_written", "error_type",
            ]].head(50)
            st.dataframe(display, width='stretch', hide_index=True)
            timeline = runs.dropna(subset=["started_at"]).copy()
            if not timeline.empty:
                fig = px.scatter(
                    timeline, x="started_at", y="pipeline_name", color="execution_status",
                    size=pd.to_numeric(timeline["duration_seconds"], errors="coerce").fillna(1).clip(lower=1),
                    hover_name="run_id", title="Runs over time (bubble size = duration)",
                    color_discrete_sequence=PALETTE,
                )
                fig.update_layout(margin=dict(l=10, r=10, t=50, b=10), legend_title_text="")
                st.plotly_chart(fig, width='stretch')

        st.subheader("Dataset freshness")
        if not obs_datasets.empty:
            latest = (obs_datasets.sort_values("recorded_at")
                      .groupby(["source_name", "dataset_name"], as_index=False).tail(1))
            latest["freshness_hours"] = (
                now - pd.to_datetime(latest["written_at"], errors="coerce")
            ).dt.total_seconds() / 3600
            fresh = latest.sort_values("freshness_hours", ascending=False).head(20)
            bar_chart(fresh.sort_values("freshness_hours"), "freshness_hours",
                      "dataset_name", "Hours since last write (top 20)", orientation="h")
        else:
            empty_chart("No dataset metrics recorded yet.")

        st.subheader("Record volume trends")
        if not obs_datasets.empty:
            datasets_list = sorted(obs_datasets["dataset_name"].unique())
            chosen = st.selectbox("Dataset", datasets_list,
                                  index=datasets_list.index("postings") if "postings" in datasets_list else 0)
            history = (obs_datasets[obs_datasets["dataset_name"] == chosen]
                       .sort_values("recorded_at"))
            if not history.empty:
                line_chart(history, "recorded_at", "records_written", "source_name",
                           f"Records written per run: {chosen}")
        else:
            empty_chart()

        st.subheader("Source health")
        if not obs_sources.empty:
            st.dataframe(obs_sources, width='stretch', hide_index=True)
            failing = obs_sources[obs_sources["consecutive_failures"].fillna(0) > 0]
            if failing.empty:
                st.caption("No source currently has consecutive failures.")
            else:
                st.warning(f"{len(failing)} source(s) with consecutive failures: "
                           + ", ".join(failing["source_name"].tolist()))
        else:
            empty_chart("No source health recorded yet.")

        st.subheader("Quality history")
        if not obs_quality.empty:
            chart = obs_quality.sort_values("last_recorded_at").tail(30).melt(
                id_vars=["run_id", "last_recorded_at"],
                value_vars=["passed", "warnings", "failed"],
                var_name="result", value_name="check_count",
            )
            fig = px.bar(chart, x="last_recorded_at", y="check_count", color="result",
                         title="dbt check results per run",
                         color_discrete_map={"passed": "#2ca02c", "warnings": "#ff7f0e",
                                             "failed": "#d62728"})
            fig.update_layout(margin=dict(l=10, r=10, t=50, b=10), legend_title_text="")
            st.plotly_chart(fig, width='stretch')
        else:
            empty_chart("No dbt quality results recorded yet.")

        st.subheader("Active anomalies")
        if not obs_anomalies.empty:
            severities = st.multiselect("Severity", ["critical", "warning", "info"],
                                        default=["critical", "warning"])
            shown = active[active["severity"].isin(severities)] if not active.empty else active
            if shown.empty:
                st.caption("No active anomalies for the selected severities.")
            else:
                st.dataframe(shown, width='stretch', hide_index=True)
        else:
            st.caption("No anomalies recorded. Detection runs after each pipeline run with dbt.")

        st.subheader("Historical execution details")
        if not obs_runs.empty:
            run_choice = st.selectbox("Run", runs.sort_values("started_at", ascending=False)["run_id"])
            detail = runs[runs["run_id"] == run_choice]
            st.dataframe(detail.T, width='stretch')
            if not obs_source_events.empty:
                st.markdown("**Source events**")
                st.dataframe(obs_source_events[obs_source_events["run_id"] == run_choice],
                             width='stretch', hide_index=True)
            if not obs_datasets.empty:
                st.markdown("**Dataset writes**")
                st.dataframe(obs_datasets[obs_datasets["run_id"] == run_choice],
                             width='stretch', hide_index=True)
            if not obs_quality_results.empty:
                st.markdown("**Quality checks**")
                checks = obs_quality_results[obs_quality_results["run_id"] == run_choice]
                st.dataframe(checks, width='stretch', hide_index=True)

    # ------------------------------------------------------------- quality tab
    with tab_quality:
        st.subheader("Posting source quality scorecard")
        if not source_scorecard.empty:
            st.dataframe(
                source_scorecard[[
                    "source_key", "postings", "tech_share", "country_identified_share",
                    "salary_disclosed_share", "avg_skills_per_posting", "duplicate_share",
                    "quality_score", "quality_rank",
                ]].sort_values("quality_rank"),
                width='stretch', hide_index=True,
            )
            bar_chart(
                source_scorecard.sort_values("quality_score"),
                "quality_score", "source_key",
                "Relative source quality score (heuristic ranking among collected sources)",
                orientation="h",
            )
            st.caption(
                "The score is a weighted percentile composite of country coverage, salary "
                "disclosure, skill richness, role diversity, freshness and uniqueness. It ranks "
                "the sources collected here; none of them is a representative sample of the "
                "labour market."
            )

        st.subheader("Cross-source duplicates")
        if not posting_duplicates.empty:
            cross = posting_duplicates[posting_duplicates["is_cross_source"]].sort_values(
                "n_postings", ascending=False
            )
            st.dataframe(
                cross[["company_norm", "title_norm", "country_key", "posted_month",
                       "n_postings", "n_sources", "sources"]],
                width='stretch', hide_index=True,
            )
            st.caption(
                f"{len(cross)} groups appear in more than one source under the same "
                "employer, title, country and month. Matching is conservative and does "
                "not merge reposts from different months."
            )

        st.subheader("Where postings come from")
        if not country_source.empty:
            pivot = country_source.pivot_table(
                index="source_key", columns="country_key", values="share_of_source", aggfunc="max"
            )
            fig = go.Figure(go.Heatmap(
                z=pivot.to_numpy(),
                x=pivot.columns.tolist(),
                y=pivot.index.tolist(),
                colorscale="Blues",
                colorbar=dict(title="Share of source"),
                hovertemplate="%{y} -> %{x}: %{z:.1%}<extra></extra>",
            ))
            fig.update_layout(
                title="Country mix of each posting source (XX = unknown or global)",
                margin=dict(l=10, r=10, t=50, b=10),
            )
            st.plotly_chart(fig, width='stretch')

        st.subheader("Data quality checks")
        if not quality.empty:
            st.dataframe(quality, width='stretch', hide_index=True)
        st.subheader("Data source catalog")
        if not sources.empty:
            st.dataframe(sources[["id", "name", "owner", "source_type", "status",
                                  "limitations"]],
                         width='stretch', hide_index=True)

        st.subheader("All executive KPIs")
        if not kpis.empty:
            st.dataframe(kpis[["metric_key", "metric_name", "metric_text", "description"]],
                         width='stretch', hide_index=True)


if __name__ == "__main__":
    main()
