"""Integration tests against the built DuckDB warehouse.

These tests encode the business rules of the Gold layer: unique grains,
referential integrity, bounded indices and traceable KPIs. They are skipped
when the warehouse has not been built.
"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.integration


def scalar(con, sql: str):
    return con.execute(sql).fetchone()[0]


def test_gold_schema_exists(warehouse):
    schemas = {row[0] for row in warehouse.execute(
        "select distinct table_schema from information_schema.tables"
    ).fetchall()}
    assert {"main_silver", "main_gold"}.issubset(schemas)


def test_fact_grains_are_unique(warehouse):
    assert scalar(warehouse, """
        select count(*) from (
            select date_key, country_key, role_key from main_gold.fct_role_demand
            group by 1, 2, 3 having count(*) > 1
        )
    """) == 0
    assert scalar(warehouse, """
        select count(*) from (
            select date_key, country_key, role_key, skill_key
            from main_gold.fct_skill_demand
            group by 1, 2, 3, 4 having count(*) > 1
        )
    """) == 0
    assert scalar(warehouse, """
        select count(*) from (
            select series_key, date_key from main_gold.fct_labor_market_monthly
            group by 1, 2 having count(*) > 1
        )
    """) == 0


def test_dimension_keys_are_unique(warehouse):
    for table, key in [
        ("dim_role", "role_id"),
        ("dim_country", "country_code"),
        ("dim_skill", "skill_id"),
        ("dim_occupation", "occupation_key"),
        ("dim_date", "date_key"),
        ("dim_industry", "industry_key"),
        ("dim_data_source", "source_key"),
    ]:
        duplicates = scalar(warehouse, f"""
            select count(*) from (
                select {key} from main_gold.{table}
                group by 1 having count(*) > 1
            )
        """)
        assert duplicates == 0, f"{table}.{key} is not unique"


def test_referential_integrity(warehouse):
    assert scalar(warehouse, """
        select count(*) from main_gold.fct_role_demand f
        left join main_gold.dim_role r on f.role_key = r.role_id
        where r.role_id is null
    """) == 0
    assert scalar(warehouse, """
        select count(*) from main_gold.fct_skill_demand f
        left join main_gold.dim_skill s on f.skill_key = s.skill_id
        where s.skill_id is null
    """) == 0
    assert scalar(warehouse, """
        select count(*) from main_gold.fct_role_demand f
        left join main_gold.dim_country c on f.country_key = c.country_code
        where c.country_code is null
    """) == 0


def test_posting_fact_matches_distinct_postings(warehouse):
    postings = scalar(warehouse, "select count(*) from main_gold.fct_job_postings")
    distinct_ids = scalar(
        warehouse, "select count(distinct posting_id) from main_gold.fct_job_postings"
    )
    assert postings == distinct_ids
    # Every posting source is traceable to the source catalog.
    orphan_sources = scalar(warehouse, """
        select count(distinct f.source_key) from main_gold.fct_job_postings f
        left join main_gold.dim_data_source d on f.source_key = d.id
        where d.id is null
    """)
    assert orphan_sources == 0


def test_canonicalization_preserves_every_posting(warehouse):
    fact, canonical, distinct_keys = warehouse.execute("""
        select
            (select count(*) from main_gold.fct_job_postings),
            (select count(*) from main_silver.int_posting_canonical),
            (select count(distinct posting_key) from main_silver.int_posting_canonical)
    """).fetchone()
    assert fact == canonical == distinct_keys


def test_source_scorecard_covers_every_posting_source(warehouse):
    missing = warehouse.execute("""
        select distinct p.source_key
        from main_gold.fct_job_postings p
        left join main_gold.mart_source_quality_scorecard s using (source_key)
        where s.source_key is null
    """).fetchall()
    assert missing == []
    bad = warehouse.execute("""
        select count(*) from main_gold.mart_source_quality_scorecard
        where quality_score < 0 or quality_score > 1
           or country_identified_share < 0 or country_identified_share > 1
           or salary_disclosed_share < 0 or salary_disclosed_share > 1
    """).fetchone()[0]
    assert bad == 0


def test_duplicate_groups_are_consistent(warehouse):
    bad = warehouse.execute("""
        select count(*) from main_gold.mart_posting_duplicates
        where n_postings < 2 or n_sources < 1 or n_sources > n_postings
           or (is_cross_source and n_sources < 2)
    """).fetchone()[0]
    assert bad == 0


def test_country_source_shares_are_bounded(warehouse):
    bad = warehouse.execute("""
        select count(*) from main_gold.mart_country_source_coverage
        where share_of_source < 0 or share_of_source > 1
           or share_of_country < 0 or share_of_country > 1
    """).fetchone()[0]
    assert bad == 0


def test_skill_momentum_uses_the_posting_source_consistently(warehouse):
    # The HN-only restriction is what prevents source-mix changes from looking
    # like skill growth. tech_postings must equal the HN tech postings per year.
    mismatches = warehouse.execute("""
        with momentum as (
            select distinct year, tech_postings from main_gold.mart_skill_momentum
        ),
        postings as (
            select cast(year(posted_month) as integer) as year, count(*) as tech_postings
            from main_gold.fct_job_postings
            where source = 'hackernews' and is_tech and posted_month is not null
            group by 1
        )
        select count(*) from (
            (select * from momentum except select * from postings)
            union all
            (select * from postings except select * from momentum)
        )
    """).fetchone()[0]
    assert mismatches == 0


def test_skill_role_shares_sum_to_one(warehouse):
    bad = warehouse.execute("""
        select count(*) from (
            select year, skill_id, sum(role_share) as total
            from main_gold.mart_skill_role_shift
            group by 1, 2
            having abs(sum(role_share) - 1) > 0.01
        )
    """).fetchone()[0]
    assert bad == 0


def test_skill_pair_counts_are_consistent(warehouse):
    bad = warehouse.execute("""
        select count(*) from main_gold.mart_skill_pair_trends
        where n_pairs > least(n_postings_a, n_postings_b)
           or n_pairs < 20
           or lift <= 0
    """).fetchone()[0]
    assert bad == 0


def test_demand_vs_employment_shares_are_consistent(warehouse):
    row = warehouse.execute("""
        select round(sum(employment_share), 4), round(sum(posting_share), 4)
        from main_gold.mart_role_demand_vs_employment
    """).fetchone()
    assert abs(row[0] - 1) < 0.01
    assert abs(row[1] - 1) < 0.01
    bad = warehouse.execute("""
        select count(*) from main_gold.mart_role_demand_vs_employment
        where official_employment_2025 is null
          and (employment_share is not null or demand_concentration is not null)
    """).fetchone()[0]
    assert bad == 0


def test_country_indicator_context_uses_the_latest_year(warehouse):
    bad = warehouse.execute("""
        with expected as (
            select country_code, indicator_code, max(year) as year
            from main_silver.stg_worldbank
            where value is not null
            group by 1, 2
        )
        select count(*)
        from main_gold.mart_country_indicator_context c
        inner join expected e
            on c.country_iso3 = e.country_code and c.indicator_code = e.indicator_code
        where c.year <> e.year
    """).fetchone()[0]
    assert bad == 0


def test_tech_readiness_covers_six_countries_and_is_bounded(warehouse):
    countries = warehouse.execute("""
        select count(*) from main_gold.mart_country_tech_readiness
        where country_key in ('US', 'MX', 'CA', 'GB', 'DE', 'IN')
    """).fetchone()[0]
    assert countries == 6
    bad = warehouse.execute("""
        select count(*) from main_gold.mart_country_tech_readiness
        where component_count < 4
           or tech_readiness_score < 0 or tech_readiness_score > 1
    """).fetchone()[0]
    assert bad == 0


def test_exposure_indices_are_bounded(warehouse):
    assert scalar(warehouse, """
        select count(*) from main_silver.int_occupation_exposure
        where overall_exposure_index < 0 or overall_exposure_index > 1
           or automation_index < 0 or automation_index > 1
           or augmentation_index < 0 or augmentation_index > 1
    """) == 0


def test_role_exposure_has_full_coverage_for_primary_roles(warehouse):
    missing = scalar(warehouse, """
        select count(*) from main_gold.mart_role_ai_exposure
        where overall_exposure_index is null
    """)
    assert missing == 0


def test_automation_and_augmentation_are_distinct_constructs(warehouse):
    # They should not be perfectly correlated; if they were, the decomposition
    # would add no information.
    corr = scalar(warehouse, """
        select corr(automation_index, augmentation_index)
        from main_gold.mart_role_ai_exposure
    """)
    assert corr is not None
    assert -0.99 < corr < 0.99


def test_salary_observations_have_plausibility_flag(warehouse):
    total = scalar(warehouse, "select count(*) from main_gold.fct_salary_observations")
    assert total > 0
    flagged = scalar(warehouse, """
        select count(*) from main_gold.fct_salary_observations where is_plausible
    """)
    assert 0 < flagged <= total


def test_salary_fact_grain_is_one_row_per_posting(warehouse):
    rows, keys = warehouse.execute("""
        select count(*), count(distinct salary_observation_key)
        from main_gold.fct_salary_observations
    """).fetchone()
    assert rows == keys, "salary fact contains duplicate posting keys (join fan-out)"


def test_fx_rates_are_unique_per_currency(warehouse):
    duplicates = warehouse.execute("""
        select currency, count(*) from main_silver.int_fx_rates
        group by 1 having count(*) > 1
    """).fetchall()
    assert duplicates == [], f"duplicated currencies: {duplicates}"
    usd = warehouse.execute("""
        select lcu_per_usd from main_silver.int_fx_rates where currency = 'USD'
    """).fetchall()
    assert len(usd) == 1 and usd[0][0] == 1.0


def test_country_comparison_covers_six_markets(warehouse):
    countries = scalar(warehouse, """
        select count(distinct country_code) from main_gold.mart_country_comparison
        where country_code in ('US', 'MX', 'CA', 'GB', 'DE', 'IN')
    """)
    assert countries == 6


def test_mexico_data_is_present(warehouse):
    employed = scalar(warehouse, """
        select sum(employed) from main_gold.fct_mexico_employment where is_tech
    """)
    assert employed is not None and employed > 0
    assert scalar(warehouse, """
        select count(*) from main_gold.fct_mexico_employment
        where weighted_median_income_mxn is not null
    """) > 0


def test_official_employment_is_not_fabricated_for_derived_roles(warehouse):
    # Data analysis and ML/AI engineering have no dedicated SOC; official
    # employment must be null, not a made-up number.
    for role in ("data_analysis", "ml_ai_engineering"):
        value = warehouse.execute(
            "select official_employment_2025 from main_gold.dim_role where role_id = ?",
            [role],
        ).fetchone()[0]
        assert value is None, f"{role} should not have official employment"


def test_executive_kpis_are_complete(warehouse):
    duplicates = scalar(warehouse, """
        select count(*) from (
            select metric_key from main_gold.mart_executive_kpis
            group by 1 having count(*) > 1
        )
    """)
    assert duplicates == 0
    required = {
        "tech_postings_last_12m", "median_tech_salary_usd", "us_primary_tech_employment",
        "median_role_ai_exposure", "mexico_tech_employment", "validated_sources",
    }
    keys = {row[0] for row in warehouse.execute(
        "select metric_key from main_gold.mart_executive_kpis"
    ).fetchall()}
    assert required <= keys


def test_data_quality_mart_has_no_failures(warehouse):
    failures = scalar(warehouse, """
        select count(*) from main_gold.mart_data_quality where status = 'fail'
    """)
    assert failures == 0


def test_source_catalog_is_traceable(warehouse):
    statuses = dict(warehouse.execute("""
        select status, count(*) from main_gold.dim_data_source group by 1
    """).fetchall())
    assert statuses.get("validated", 0) >= 10
    assert statuses.get("inaccessible", 0) >= 1
    # Every source row must keep its limitations text.
    assert scalar(warehouse, """
        select count(*) from main_gold.dim_data_source
        where limitations is null or trim(limitations) = ''
    """) == 0


def test_onet_ability_profile_is_bounded_and_broad(warehouse):
    rows, lowest, highest = warehouse.execute("""
        select count(*),
               min(least(analytical_ability, communication_ability,
                         technical_knowledge, investigative_interest)),
               max(greatest(analytical_ability, communication_ability,
                            technical_knowledge, investigative_interest))
        from main_silver.int_onet_ability_profile
    """).fetchone()
    assert rows > 500
    assert lowest >= 0 and highest <= 1


def test_exposure_analysis_includes_ability_findings(warehouse):
    exists = warehouse.execute("""
        select count(*) from information_schema.tables
        where table_schema = 'main_gold' and table_name = 'mart_exposure_outcomes'
    """).fetchone()[0]
    if not exists:
        pytest.skip("run scripts/run_exposure_analysis.py first")
    ids = {row[0] for row in warehouse.execute(
        "select analysis_id from main_gold.mart_exposure_outcomes"
    ).fetchall()}
    expected = {
        "exposure_vs_investigative_interest_pearson",
        "exposure_vs_technical_knowledge_pearson",
        "automation_vs_conventional_interest_pearson",
        "wage_vs_analytical_ability_pearson",
    }
    assert expected <= ids
