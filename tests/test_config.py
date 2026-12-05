"""Configuration and seed consistency tests."""

from __future__ import annotations

import csv
from pathlib import Path

from tech_jobs.config import get_settings, load_sources, source_registry


def test_settings_paths_are_absolute():
    settings = get_settings()
    assert settings.warehouse.is_absolute()
    assert settings.bronze_dir.is_absolute()
    assert settings.export_dir.is_absolute()


def test_source_registry_has_required_fields():
    required = {"id", "name", "owner", "url", "source_type", "frequency",
                "availability", "license", "limitations", "used_for", "status"}
    sources = load_sources()
    assert len(sources) >= 15
    ids = [s["id"] for s in sources]
    assert len(ids) == len(set(ids)), "source ids must be unique"
    for source in sources:
        assert required <= set(source), f"{source.get('id')} missing fields"
        assert source["status"] in {
            "validated", "validated_with_limits", "not_used", "inaccessible"
        }


def test_seed_data_sources_matches_source_catalog(project_root: Path):
    seed_path = project_root / "dbt_project" / "seeds" / "data_sources.csv"
    with seed_path.open(encoding="utf-8", newline="") as fh:
        seed_ids = {row["id"] for row in csv.DictReader(fh)}
    assert seed_ids == set(source_registry())


def test_role_taxonomy_seed_is_consistent(project_root: Path):
    seed_dir = project_root / "dbt_project" / "seeds"
    with (seed_dir / "role_taxonomy.csv").open(encoding="utf-8", newline="") as fh:
        roles = list(csv.DictReader(fh))
    role_ids = {r["role_id"] for r in roles}
    assert len(role_ids) == len(roles), "role_id must be unique"
    assert "non_tech" in role_ids

    with (seed_dir / "soc_role_primary.csv").open(encoding="utf-8", newline="") as fh:
        primary = list(csv.DictReader(fh))
    primary_socs = [r["soc_code"] for r in primary]
    assert len(primary_socs) == len(set(primary_socs)), "each SOC must have one primary role"
    assert {r["role_id"] for r in primary} <= role_ids

    with (seed_dir / "occupation_soc.csv").open(encoding="utf-8", newline="") as fh:
        occ = list(csv.DictReader(fh))
    assert {r["role_id"] for r in occ} <= role_ids


def test_country_seed_covers_required_markets(project_root: Path):
    with (project_root / "dbt_project" / "seeds" / "countries.csv").open(
        encoding="utf-8", newline=""
    ) as fh:
        rows = list(csv.DictReader(fh))
    codes = {r["country_code"] for r in rows}
    assert {"US", "MX", "CA", "GB", "DE", "IN"} <= codes
    assert len(codes) == len(rows), "country_code must be unique"


def test_skills_seed_is_unique(project_root: Path):
    with (project_root / "dbt_project" / "seeds" / "skills.csv").open(
        encoding="utf-8", newline=""
    ) as fh:
        rows = list(csv.DictReader(fh))
    ids = [r["skill_id"] for r in rows]
    assert len(ids) == len(set(ids))
    assert any(r["is_ai_related"].lower() == "true" for r in rows)
