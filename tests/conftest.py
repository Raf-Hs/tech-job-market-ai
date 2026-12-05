"""Shared fixtures for the test suite."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

WAREHOUSE = Path(os.environ.get("DUCKDB_PATH", ROOT / "data" / "warehouse" / "tech_jobs.duckdb"))


@pytest.fixture(scope="session")
def project_root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def warehouse_path() -> Path:
    return WAREHOUSE


@pytest.fixture(scope="session")
def warehouse(warehouse_path: Path):
    """Read-only DuckDB connection to the built warehouse.

    Integration tests are skipped when the warehouse has not been built; the
    unit tests never require data downloads.
    """
    if not warehouse_path.exists():
        pytest.skip(f"Warehouse not built at {warehouse_path}")
    import duckdb

    con = duckdb.connect(str(warehouse_path), read_only=True)
    yield con
    con.close()


def query_df(con, sql: str, params: list | None = None):
    return con.execute(sql, params or []).fetchdf()
