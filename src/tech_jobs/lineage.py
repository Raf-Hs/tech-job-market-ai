"""Lightweight lineage log for Python ingestion and export steps.

The dbt project carries model-level lineage through ref()/source() and
exposures. This module records cross-system lineage (HTTP source -> bronze
dataset -> downstream artifact) in a JSONL audit file.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tech_jobs.config import get_settings
from tech_jobs.storage import utc_iso


def record_lineage(
    *,
    source: str,
    target: str,
    operation: str,
    rows: int | None = None,
    metadata: dict[str, Any] | None = None,
    run_id: str | None = None,
) -> None:
    settings = get_settings()
    settings.quality_dir.mkdir(parents=True, exist_ok=True)
    path: Path = settings.quality_dir / "lineage.jsonl"
    rec = {
        "recorded_at": utc_iso(),
        "run_id": run_id,
        "source": source,
        "target": target,
        "operation": operation,
        "rows": rows,
        "metadata": metadata or {},
    }
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, default=str) + "\n")
