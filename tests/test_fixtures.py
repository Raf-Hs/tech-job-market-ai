"""Tests for the empty-Bronze fixture used by the CI dbt build."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location(
    "empty_bronze", ROOT / "tests" / "fixtures" / "empty_bronze.py"
)
empty_bronze = importlib.util.module_from_spec(_SPEC)
assert _SPEC.loader is not None
_SPEC.loader.exec_module(empty_bronze)


def test_to_arrow_maps_supported_types():
    assert empty_bronze.to_arrow("VARCHAR") == pa.string()
    assert empty_bronze.to_arrow("BIGINT") == pa.int64()
    assert empty_bronze.to_arrow("INTEGER") == pa.int32()
    assert empty_bronze.to_arrow("DOUBLE") == pa.float64()
    assert empty_bronze.to_arrow("BOOLEAN") == pa.bool_()
    assert empty_bronze.to_arrow("DATE") == pa.date32()
    assert empty_bronze.to_arrow("TIMESTAMP") == pa.timestamp("us")
    assert empty_bronze.to_arrow("TIMESTAMP WITH TIME ZONE") == pa.timestamp("us", tz="UTC")
    # DuckDB quotes the type of an all-null column.
    assert empty_bronze.to_arrow('"NULL"') == pa.string()
    assert empty_bronze.to_arrow("DECIMAL(18,2)") == pa.float64()


def test_to_arrow_rejects_unknown_types():
    try:
        empty_bronze.to_arrow("STRUCT(a INT)")
    except SystemExit as exc:
        assert "Unsupported" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("expected SystemExit")


def test_write_empty_sources_has_schema_and_no_rows(tmp_path: Path):
    schema_path = tmp_path / "schema.json"
    schema_path.write_text(json.dumps({
        "demo/items": [
            {"name": "id", "type": "BIGINT"},
            {"name": "title", "type": "VARCHAR"},
        ]
    }), encoding="utf-8")
    count = empty_bronze.write_empty_sources(tmp_path / "bronze", schema_path)
    assert count == 1
    table = pq.read_table(tmp_path / "bronze" / "demo" / "items" / "latest" / "part-000.parquet")
    assert table.num_rows == 0
    assert table.schema.field("id").type == pa.int64()
    assert table.schema.field("title").type == pa.string()


def test_committed_schema_manifest_covers_all_sources(project_root: Path):
    schema = json.loads((project_root / "tests" / "fixtures" / "bronze_schema.json").read_text())
    assert len(schema) >= 30
    for columns in schema.values():
        assert columns, "a dataset must have at least one column"
        assert {"name", "type"} <= set(columns[0])
