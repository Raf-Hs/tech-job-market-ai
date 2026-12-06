"""Tests for incremental materialization.

The fast tests read the dbt manifest. The full incremental-vs-full-refresh
verification rebuilds dbt models several times, so it is opt-in:

    RUN_INCREMENTAL_VERIFICATION=1 pytest -q tests/test_incremental.py
"""

from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    "fct_job_postings": "posting_key",
    "fct_salary_observations": "salary_observation_key",
}


@pytest.fixture(scope="module")
def manifest() -> dict:
    path = ROOT / "dbt_project" / "target" / "manifest.json"
    if not path.exists():
        pytest.skip("dbt manifest not built; run dbt build first")
    return json.loads(path.read_text(encoding="utf-8"))


def _models(manifest: dict) -> dict[str, dict]:
    return {
        node["name"]: node
        for node in manifest["nodes"].values()
        if node["resource_type"] == "model"
    }


def test_only_the_justified_models_are_incremental(manifest):
    models = _models(manifest)
    incremental = {
        name: node
        for name, node in models.items()
        if node["config"].get("materialized") == "incremental"
    }
    assert set(incremental) == set(EXPECTED), (
        "Incremental materialization must stay limited to the measured facts"
    )
    for name, key in EXPECTED.items():
        assert incremental[name]["config"]["unique_key"] == key
        assert incremental[name]["config"]["incremental_strategy"] == "delete+insert"
        assert incremental[name]["config"]["on_schema_change"] == "append_new_columns"


def test_lookback_is_configured():
    config = yaml.safe_load((ROOT / "dbt_project" / "dbt_project.yml").read_text(encoding="utf-8"))
    lookback = config["vars"]["incremental_lookback_months"]
    assert isinstance(lookback, int) and lookback >= 12


def test_incremental_models_keep_their_grain_tests(manifest):
    tests_by_model: dict[str, list[str]] = {}
    for node in manifest["nodes"].values():
        if node["resource_type"] != "test":
            continue
        for parent in node.get("depends_on", {}).get("nodes", []):
            if parent.startswith("model."):
                tests_by_model.setdefault(parent.split(".")[-1], []).append(node["name"])
    for name in EXPECTED:
        names = " ".join(tests_by_model.get(name, []))
        assert "unique" in names or "assert" in names


@pytest.mark.integration
@pytest.mark.skipif(
    not os.environ.get("RUN_INCREMENTAL_VERIFICATION"),
    reason="set RUN_INCREMENTAL_VERIFICATION=1 to rebuild dbt models several times",
)
def test_incremental_reconciles_with_full_refresh():
    if not (ROOT / "data" / "warehouse" / "tech_jobs.duckdb").exists():
        pytest.skip("warehouse not built")
    spec = importlib.util.spec_from_file_location(
        "verify_incremental", ROOT / "scripts" / "verify_incremental.py"
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    assert module.main(["--models", "fct_job_postings"]) == 0
