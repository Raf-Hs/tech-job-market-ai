"""Tests for the reproducible analytical reports."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location("analytics_cli", ROOT / "scripts" / "analytics.py")
analytics = importlib.util.module_from_spec(_SPEC)
assert _SPEC.loader is not None
sys.modules[_SPEC.name] = analytics
_SPEC.loader.exec_module(analytics)

REQUIRED_SECTIONS = [
    "## Question",
    "## Metric definition",
    "## Source datasets",
    "## Transformation models",
    "## Filters",
    "## Observation period",
    "## Methodology",
    "## Results",
    "## Limitations",
    "## Reproduction command",
]


def test_finding_registry_is_unique_and_complete():
    ids = [f.finding_id for f in analytics.FINDINGS]
    assert len(ids) == len(set(ids))
    for finding in analytics.FINDINGS:
        for attribute in ("title", "question", "metric_definition", "source_datasets",
                          "transformation_models", "filters", "observation_period",
                          "methodology", "limitations", "sql"):
            assert getattr(finding, attribute), f"{finding.finding_id}.{attribute} is empty"


def test_to_markdown_formats_and_escapes():
    frame = pd.DataFrame({
        "name": ["a|b", "c"],
        "value": [1.23456, 2.0],
    })
    text = analytics.to_markdown(frame)
    assert "a\\|b" in text
    assert "1.2346" in text
    assert text.splitlines()[0] == "| name | value |"


def test_to_markdown_handles_empty():
    assert analytics.to_markdown(pd.DataFrame()) == "_No rows for the current snapshot._"


def test_list_findings(capsys):
    assert analytics.main(["--list"]) == 0
    output = capsys.readouterr().out
    assert "role_ai_exposure" in output
    assert "exposure_outcomes" in output


def test_unknown_finding_is_rejected():
    with pytest.raises(SystemExit):
        analytics.main(["--finding", "nope"])


@pytest.mark.integration
def test_report_contains_required_sections(tmp_path: Path):
    warehouse = ROOT / "data" / "warehouse" / "tech_jobs.duckdb"
    if not warehouse.exists():
        pytest.skip("warehouse not built")
    assert analytics.main([
        "--database", str(warehouse),
        "--out-dir", str(tmp_path),
        "--finding", "automation_vs_augmentation",
    ]) == 0
    report = (tmp_path / "automation_vs_augmentation.md").read_text(encoding="utf-8")
    for section in REQUIRED_SECTIONS:
        assert section in report
    assert "Reproduce: `python scripts/analytics.py --finding automation_vs_augmentation`" in report
    assert "**Rows returned:** 14" in report
