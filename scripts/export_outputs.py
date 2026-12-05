"""Export the Gold layer to portable files for the dashboard and reporting.

Usage (from the repository root):
    python scripts/export_outputs.py
    python scripts/export_outputs.py --format csv --schema main_gold

Outputs (data/exports/ by default):
    <table>.parquet   one file per Gold table
    <table>.csv       optional, with --format csv or --format both
    manifest.json     row counts, schema and export timestamp
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import duckdb  # noqa: E402

from tech_jobs.config import get_settings  # noqa: E402
from tech_jobs.logging_utils import configure_logging, get_logger  # noqa: E402

LOG = get_logger("exports")


def _quote(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def export_tables(
    db_path: Path,
    out_dir: Path,
    schema: str = "main_gold",
    fmt: str = "parquet",
) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path), read_only=True)
    manifest: dict = {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "database": str(db_path),
        "schema": schema,
        "tables": {},
    }
    try:
        tables = [row[0] for row in con.execute(
            "select table_name from information_schema.tables "
            "where table_schema = ? and table_type = 'BASE TABLE' order by 1",
            [schema],
        ).fetchall()]
        if not tables:
            raise SystemExit(f"No tables found in schema {schema} of {db_path}")

        for table in tables:
            rows = con.execute(
                f"select count(*) from {_quote(schema)}.{_quote(table)}"
            ).fetchone()[0]
            columns = [row[0] for row in con.execute(
                f"describe {_quote(schema)}.{_quote(table)}"
            ).fetchall()]
            written = []
            if fmt in ("parquet", "both"):
                target = out_dir / f"{table}.parquet"
                con.execute(
                    f"copy (select * from {_quote(schema)}.{_quote(table)}) "
                    f"to '{target.as_posix()}' (format parquet, overwrite true)"
                )
                written.append(target.name)
            if fmt in ("csv", "both"):
                target = out_dir / f"{table}.csv"
                con.execute(
                    f"copy (select * from {_quote(schema)}.{_quote(table)}) "
                    f"to '{target.as_posix()}' (format csv, header true, overwrite true)"
                )
                written.append(target.name)
            manifest["tables"][table] = {
                "rows": rows,
                "columns": columns,
                "files": written,
            }
            LOG.info("Exported %-32s rows=%-8s files=%s", table, rows, ",".join(written))
    finally:
        con.close()

    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    LOG.info("Wrote %s", manifest_path)
    return manifest


def main(argv: list[str] | None = None) -> int:
    settings = get_settings()
    parser = argparse.ArgumentParser(description="Export Gold tables")
    parser.add_argument("--database", default=str(settings.warehouse))
    parser.add_argument("--out-dir", default=str(settings.export_dir))
    parser.add_argument("--schema", default="main_gold")
    parser.add_argument("--format", choices=["parquet", "csv", "both"], default="parquet")
    args = parser.parse_args(argv)

    configure_logging()
    db_path = Path(args.database)
    if not db_path.exists():
        raise SystemExit(f"Warehouse not found: {db_path}. Run dbt build first.")
    manifest = export_tables(db_path, Path(args.out_dir), args.schema, args.format)
    print(json.dumps({"tables": len(manifest["tables"]),
                      "out_dir": args.out_dir}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
