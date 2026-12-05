"""Create zero-row Bronze Parquet files from the committed schema manifest.

This lets CI run the full dbt graph (``dbt build --empty``) without downloading
or committing any data. The files contain the real column names and types and
no records at all, so no analytical value is fabricated.

Usage (from the repository root):
    python tests/fixtures/empty_bronze.py
    python tests/fixtures/empty_bronze.py --out-dir data/bronze
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = Path(__file__).with_name("bronze_schema.json")

TYPE_MAP: dict[str, pa.DataType] = {
    "VARCHAR": pa.string(),
    "BIGINT": pa.int64(),
    "INTEGER": pa.int32(),
    "DOUBLE": pa.float64(),
    "BOOLEAN": pa.bool_(),
    "DATE": pa.date32(),
    "TIMESTAMP": pa.timestamp("us"),
    "TIMESTAMP WITH TIME ZONE": pa.timestamp("us", tz="UTC"),
    "NULL": pa.string(),
}


def to_arrow(duckdb_type: str) -> pa.DataType:
    normalized = duckdb_type.strip().strip('"').upper()
    if normalized in TYPE_MAP:
        return TYPE_MAP[normalized]
    if normalized.startswith("DECIMAL"):
        return pa.float64()
    raise SystemExit(f"Unsupported DuckDB type in schema manifest: {duckdb_type}")


def write_empty_sources(out_dir: Path, schema_path: Path = SCHEMA_PATH) -> int:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    for dataset, columns in schema.items():
        source, name = dataset.split("/", 1)
        target_dir = out_dir / source / name / "latest"
        target_dir.mkdir(parents=True, exist_ok=True)
        table = pa.table(
            {column["name"]: pa.array([], type=to_arrow(column["type"])) for column in columns}
        )
        pq.write_table(table, target_dir / "part-000.parquet")
    return len(schema)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", default=str(ROOT / "data" / "bronze"))
    parser.add_argument("--schema", default=str(SCHEMA_PATH))
    args = parser.parse_args()
    count = write_empty_sources(Path(args.out_dir), Path(args.schema))
    print(f"Wrote {count} empty Bronze datasets to {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
