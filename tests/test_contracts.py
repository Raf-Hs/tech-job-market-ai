"""Regression tests for enforced dbt data contracts.

Reads the dbt manifest produced by the last build. Skipped when no manifest
exists (for example, unit-test-only CI). This prevents a contract from being
silently removed or a column from losing its declared type.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

CONTRACTED_MODELS = {
    "dim_role",
    "fct_job_postings",
    "fct_salary_observations",
    "fct_occupation_employment",
    "mart_role_ai_exposure",
    "int_fx_rates",
}


@pytest.fixture(scope="module")
def manifest(project_root: Path) -> dict:
    path = project_root / "dbt_project" / "target" / "manifest.json"
    if not path.exists():
        pytest.skip("dbt manifest not built; run dbt build first")
    return json.loads(path.read_text(encoding="utf-8"))


def _models(manifest: dict) -> dict[str, dict]:
    return {
        node["name"]: node
        for node in manifest["nodes"].values()
        if node["resource_type"] == "model"
    }


def test_contracted_models_are_present(manifest):
    models = _models(manifest)
    missing = CONTRACTED_MODELS - set(models)
    assert missing == set()


def test_contracts_are_enforced(manifest):
    models = _models(manifest)
    for name in sorted(CONTRACTED_MODELS):
        contract = models[name]["config"].get("contract") or {}
        assert contract.get("enforced") is True, f"{name} contract is not enforced"


def test_every_contracted_column_has_a_type(manifest):
    models = _models(manifest)
    for name in sorted(CONTRACTED_MODELS):
        columns = models[name]["columns"]
        assert columns, f"{name} has no declared columns"
        untyped = [column for column, meta in columns.items() if not meta.get("data_type")]
        assert untyped == [], f"{name} has untyped columns: {untyped}"


def test_critical_tests_exist_for_contracted_models(manifest):
    tests_by_model: dict[str, list[str]] = {}
    for node in manifest["nodes"].values():
        if node["resource_type"] != "test":
            continue
        for parent in node.get("depends_on", {}).get("nodes", []):
            if parent.startswith("model."):
                tests_by_model.setdefault(parent.split(".")[-1], []).append(node["name"])

    for name in ("fct_job_postings", "fct_salary_observations", "mart_role_ai_exposure"):
        names = " ".join(tests_by_model.get(name, []))
        assert "unique" in names or "assert" in names, f"{name} has no uniqueness test"
        assert "not_null" in names, f"{name} has no not-null test"
