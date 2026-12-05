"""Unit tests for the Python text classification and parsing layer."""

from __future__ import annotations

import pytest

from tech_jobs.text import (
    classify_role,
    dedupe_text,
    extract_skills,
    is_remote,
    normalize_country,
    parse_salary,
    strip_html,
    validate_taxonomies,
)


def test_strip_html_removes_tags_and_scripts():
    raw = "<div>Hello <b>world</b><script>alert('x')</script><br/>Second line</div>"
    cleaned = strip_html(raw)
    assert "Hello" in cleaned
    assert "world" in cleaned
    assert "alert" not in cleaned
    assert "Second line" in cleaned


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Senior Machine Learning Engineer", "ml_ai_engineering"),
        ("Data Engineer, Analytics", "data_engineering"),
        ("Data Analyst", "data_analysis"),
        ("DevOps Engineer", "devops_cloud"),
        ("Site Reliability Engineer", "devops_cloud"),
        ("Security Engineer, AppSec", "cybersecurity"),
        ("QA Automation Engineer", "qa_testing"),
        ("Software Engineer, Backend", "software_development"),
        ("Product Designer UX", "web_design"),
        ("IT Support Specialist", "it_support"),
    ],
)
def test_classify_role(title, expected):
    assert classify_role(title) == expected


def test_classify_role_prefers_priority_order():
    # "ML platform engineer" contains both ML and platform keywords; the ML
    # rule has the highest priority in the seed.
    assert classify_role("ML Platform Engineer") == "ml_ai_engineering"


@pytest.mark.parametrize(
    ("location", "expected"),
    [
        ("San Francisco, CA", "US"),
        ("Ciudad de Mexico, Mexico", "MX"),
        ("Toronto, Canada", "CA"),
        ("London, UK", "GB"),
        ("Berlin, Germany", "DE"),
        ("Bengaluru, India", "IN"),
        ("Remote", "XX"),
        (None, "XX"),
    ],
)
def test_normalize_country(location, expected):
    assert normalize_country(location) == expected


def test_extract_skills_detects_curated_taxonomy():
    text = "We use Python, SQL, Spark, dbt and Airflow on AWS with Kubernetes."
    skills = set(extract_skills(text))
    assert {"python", "sql", "spark", "dbt", "airflow", "aws", "kubernetes"} <= skills


def test_extract_skills_marks_ai_terms():
    skills = set(extract_skills("Experience with LLMs, RAG and PyTorch required."))
    assert {"llm", "rag", "pytorch"} <= skills


def test_parse_salary_range_with_currency():
    result = parse_salary("Compensation: $120k - $160k per year")
    assert result is not None
    assert result.currency == "USD"
    assert result.period == "annual"
    assert result.min_value == 120_000
    assert result.max_value == 160_000
    assert result.confidence in {"explicit", "high"}


def test_parse_salary_hourly_is_annualized():
    result = parse_salary("Rate: $60 - $80 per hour")
    assert result is not None
    assert result.period == "hourly"
    assert result.annual_min == pytest.approx(60 * 2080)
    assert result.annual_max == pytest.approx(80 * 2080)


def test_parse_salary_rejects_equity_context():
    assert parse_salary("401k match and equity") is None


def test_parse_salary_ignores_ambiguous_bare_number():
    assert parse_salary("We have 30 employees") is None


def test_parse_salary_returns_none_for_empty():
    assert parse_salary("") is None
    assert parse_salary(None) is None


def test_dedupe_text():
    assert dedupe_text("  Senior   Data   Engineer ") == "senior data engineer"


def test_is_remote():
    assert is_remote("Remote (US)", "Engineer")
    assert is_remote("Anywhere", None)
    assert not is_remote("New York, NY", "Engineer")


def test_taxonomy_seeds_are_valid():
    assert validate_taxonomies() == []
