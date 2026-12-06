"""Configuration loading with environment-variable overrides.

The project is reproducible from the repository root. Every path is resolved
to an absolute path so dbt, the dashboard and tests agree regardless of the
current working directory.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

PROJECT_ROOT = Path(os.environ.get("PROJECT_ROOT", Path(__file__).resolve().parents[2]))
load_dotenv(PROJECT_ROOT / ".env", override=False)


def _abs(path: str | Path) -> Path:
    p = Path(path)
    return p if p.is_absolute() else (PROJECT_ROOT / p).resolve()


def _load_yaml(name: str) -> dict[str, Any]:
    path = PROJECT_ROOT / "config" / name
    if not path.exists():
        raise FileNotFoundError(f"Missing configuration file: {path}")
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


@dataclass(frozen=True)
class Settings:
    project_root: Path
    env: str
    data_dir: Path
    bronze_dir: Path
    raw_dir: Path
    warehouse: Path
    quality_dir: Path
    export_dir: Path
    log_dir: Path
    user_agent: str
    bls_api_key: str | None
    hn_start_year: int
    hn_max_threads_per_year: int
    hn_request_sleep_seconds: float
    remotive_limit: int
    arbeitnow_pages: int
    jobicy_count: int
    himalayas_limit: int
    himalayas_pages: int
    workbank_start_year: int
    workbank_end_year: int
    request_timeout_seconds: int
    max_retries: int
    backoff_seconds: float
    quality: dict[str, Any] = field(default_factory=dict)
    observability: dict[str, Any] = field(default_factory=dict)
    analysis: dict[str, Any] = field(default_factory=dict)
    dashboard: dict[str, Any] = field(default_factory=dict)
    raw: dict[str, Any] = field(default_factory=dict)

    def ensure_dirs(self) -> None:
        for p in (
            self.data_dir,
            self.bronze_dir,
            self.raw_dir,
            self.warehouse.parent,
            self.quality_dir,
            self.export_dir,
            self.log_dir,
        ):
            p.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    cfg = _load_yaml("settings.yaml")
    paths = cfg.get("paths", {})
    ing = cfg.get("ingestion", {})
    data_dir = _abs(os.environ.get("TECH_JOBS_DATA_DIR", paths.get("data_dir", "data")))
    warehouse_env = os.environ.get("DUCKDB_PATH")
    warehouse = _abs(warehouse_env) if warehouse_env else data_dir / "warehouse" / "tech_jobs.duckdb"
    raw_abs = data_dir / "raw"
    bronze_abs = data_dir / "bronze"
    quality_abs = data_dir / "quality"
    export_abs = data_dir / "exports"
    settings = Settings(
        project_root=PROJECT_ROOT,
        env=os.environ.get("TECH_JOBS_ENV", "local"),
        data_dir=data_dir,
        bronze_dir=bronze_abs,
        raw_dir=raw_abs,
        warehouse=warehouse,
        quality_dir=quality_abs,
        export_dir=export_abs,
        log_dir=data_dir / "logs",
        user_agent=os.environ.get("USER_AGENT", ing.get("user_agent", "tech-job-market-ai/1.0")),
        bls_api_key=os.environ.get("BLS_API_KEY") or None,
        hn_start_year=int(os.environ.get("HN_START_YEAR", ing.get("hn_start_year", 2019))),
        hn_max_threads_per_year=int(ing.get("hn_max_threads_per_year", 12)),
        hn_request_sleep_seconds=float(ing.get("hn_request_sleep_seconds", 0.15)),
        remotive_limit=int(ing.get("remotive_limit", 2000)),
        arbeitnow_pages=int(ing.get("arbeitnow_pages", 8)),
        jobicy_count=int(os.environ.get("JOBICY_COUNT", ing.get("jobicy_count", 100))),
        himalayas_limit=int(os.environ.get("HIMALAYAS_LIMIT", ing.get("himalayas_limit", 20))),
        himalayas_pages=int(os.environ.get("HIMALAYAS_PAGES", ing.get("himalayas_pages", 5))),
        workbank_start_year=int(ing.get("workbank_start_year", 2010)),
        workbank_end_year=int(ing.get("workbank_end_year", 2025)),
        request_timeout_seconds=int(ing.get("request_timeout_seconds", 90)),
        max_retries=int(ing.get("max_retries", 4)),
        backoff_seconds=float(ing.get("backoff_seconds", 2)),
        quality=cfg.get("quality", {}),
        observability=cfg.get("observability", {}),
        analysis=cfg.get("analysis", {}),
        dashboard=cfg.get("dashboard", {}),
        raw=cfg,
    )
    settings.ensure_dirs()
    return settings


def load_sources() -> list[dict[str, Any]]:
    return list(_load_yaml("sources.yaml").get("sources", []))


def source_registry() -> dict[str, dict[str, Any]]:
    return {s["id"]: s for s in load_sources()}


def load_seed(name: str) -> list[dict[str, Any]]:
    """Load a dbt seed CSV as a list of dictionaries (used by tests and ingestion)."""
    import csv

    path = PROJECT_ROOT / "dbt_project" / "seeds" / name
    with path.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))
