"""Export the Bronze schemas (column names and types, no rows) to JSON.

Run on a machine that has ingested data:

    python tests/fixtures/export_bronze_schema.py

The resulting ``bronze_schema.json`` is committed and used by
``empty_bronze.py`` so CI can build the whole dbt project with empty inputs.
Only schemas are exported: no records, no salaries, no postings.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]


def export(bronze_dir: Path) -> dict[str, list[dict[str, str]]]:
    con = duckdb.connect()
    schema: dict[str, list[dict[str, str]]] = {}
    for path in sorted(bronze_dir.glob("*/*/latest/*.parquet")):
        key = "/".join(path.parts[-4:-2])
        columns = con.execute(f"describe select * from read_parquet('{path.as_posix()}')").fetchall()
        schema[key] = [{"name": column[0], "type": column[1]} for column in columns]
    return schema


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bronze-dir", default=str(ROOT / "data" / "bronze"))
    parser.add_argument("--out", default=str(Path(__file__).with_name("bronze_schema.json")))
    args = parser.parse_args()
    schema = export(Path(args.bronze_dir))
    if not schema:
        raise SystemExit(f"No Bronze datasets found under {args.bronze_dir}")
    Path(args.out).write_text(json.dumps(schema, indent=2), encoding="utf-8")
    print(f"Wrote {len(schema)} dataset schemas to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
