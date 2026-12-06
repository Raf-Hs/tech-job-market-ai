"""Bronze-layer storage: immutable, timestamped Parquet snapshots with metadata.

Bronze records preserve the source payload (or a faithful tabular projection
for large bulk files) and add ingestion lineage columns. Writes are atomic and
idempotent for a given snapshot partition.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from tech_jobs import __version__
from tech_jobs.config import get_settings
from tech_jobs.logging_utils import get_logger

LOG = get_logger(__name__)


def utc_now() -> datetime:
    return datetime.now(UTC)


def utc_iso() -> str:
    return utc_now().strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class WriteResult:
    source: str
    dataset: str
    path: str
    rows: int
    sha256: str
    snapshot_date: str
    batch_id: str
    # Ingestion-time health metrics, used by the observability layer.
    duplicate_count: int | None = None
    null_count: int | None = None
    column_count: int | None = None
    schema_hash: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "dataset": self.dataset,
            "path": self.path,
            "rows": self.rows,
            "sha256": self.sha256,
            "snapshot_date": self.snapshot_date,
            "batch_id": self.batch_id,
            "duplicate_count": self.duplicate_count,
            "null_count": self.null_count,
            "column_count": self.column_count,
            "schema_hash": self.schema_hash,
        }


def _stable_hash(df: pd.DataFrame, key_cols: list[str] | None) -> pd.Series:
    if key_cols and all(c in df.columns for c in key_cols):
        payload = df[key_cols].astype(str).agg("|".join, axis=1)
        return payload.map(lambda x: hashlib.sha256(x.encode("utf-8")).hexdigest()[:32])
    try:
        return pd.util.hash_pandas_object(df, index=False).astype(str)
    except Exception:
        payload = df.astype(str).agg("|".join, axis=1)
        return payload.map(lambda x: hashlib.sha256(x.encode("utf-8")).hexdigest()[:32])


def _with_metadata(
    df: pd.DataFrame,
    source: str,
    source_url: str | None,
    batch_id: str,
    key_cols: list[str] | None,
) -> pd.DataFrame:
    out = df.copy()
    out["_ingested_at"] = utc_iso()
    out["_source_id"] = source
    out["_source_url"] = source_url or ""
    out["_batch_id"] = batch_id
    out["_pipeline_version"] = __version__
    out["_record_hash"] = _stable_hash(df, key_cols)
    return out


def _atomic_parquet(df: pd.DataFrame, dest: Path) -> str:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + f".{uuid.uuid4().hex[:8]}.tmp")
    table = pa.Table.from_pandas(df, preserve_index=False)
    pq.write_table(table, tmp, compression="zstd")
    os.replace(tmp, dest)
    h = hashlib.sha256()
    with dest.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".{uuid.uuid4().hex[:8]}.tmp")
    tmp.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    os.replace(tmp, path)


def _update_dataset_manifest(
    result: WriteResult,
    columns: list[str],
    written_at: str,
) -> None:
    """Maintain data/bronze/<source>/<dataset>/_manifest.json.

    The global ingestion manifest is append-only across sources; this
    per-dataset file is the queryable "what is in latest" record used by
    freshness checks and operators. History is capped to the last 20 writes.
    """
    settings = get_settings()
    path = settings.bronze_dir / result.source / result.dataset / "_manifest.json"
    previous: dict[str, Any] = {}
    if path.exists():
        try:
            previous = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            previous = {}
    entry = {
        **result.as_dict(),
        "event": "write",
        "written_at": written_at,
        "columns": columns,
    }
    writes = list(previous.get("writes", []))[-19:] + [entry]
    _write_json_atomic(
        path,
        {
            "source": result.source,
            "dataset": result.dataset,
            "latest": entry,
            "writes": writes,
        },
    )


def write_bronze(
    df: pd.DataFrame,
    source: str,
    dataset: str,
    *,
    source_url: str | None = None,
    snapshot_date: str | None = None,
    partition: dict[str, Any] | None = None,
    key_cols: list[str] | None = None,
    filename: str = "part-000.parquet",
) -> WriteResult:
    """Write a bronze snapshot and append a manifest line.

    Partition layout:
      data/bronze/<source>/<dataset>/snapshot_date=YYYY-MM-DD/part-000.parquet
    or, when ``partition`` is supplied:
      data/bronze/<source>/<dataset>/<k>=<v>/.../part-000.parquet
    """
    settings = get_settings()
    snap = snapshot_date or utc_now().strftime("%Y-%m-%d")
    batch_id = f"{source}-{snap}-{uuid.uuid4().hex[:10]}"
    frame = _with_metadata(df, source, source_url, batch_id, key_cols)
    rel = Path(source) / dataset
    if partition:
        for k, v in partition.items():
            rel = rel / f"{k}={v}"
    else:
        rel = rel / f"snapshot_date={snap}"
    dest = settings.bronze_dir / rel / filename
    digest = _atomic_parquet(frame, dest)
    # Publish a stable "latest" pointer file so downstream tools do not have to
    # reconcile every historical snapshot.  The snapshot itself stays immutable.
    if not partition:
        latest_dir = settings.bronze_dir / source / dataset / "latest"
        latest_dir.mkdir(parents=True, exist_ok=True)
        latest_tmp = latest_dir / f".part-{uuid.uuid4().hex[:8]}.tmp"
        shutil.copy2(dest, latest_tmp)
        os.replace(latest_tmp, latest_dir / "part-000.parquet")
    result = WriteResult(
        source,
        dataset,
        str(dest),
        int(len(frame)),
        digest,
        snap,
        batch_id,
        duplicate_count=(
            int(df.duplicated(subset=key_cols).sum())
            if key_cols and all(c in df.columns for c in key_cols)
            else None
        ),
        null_count=int(df.isna().sum().sum()),
        column_count=int(df.shape[1]),
        schema_hash=hashlib.md5("|".join(map(str, df.columns)).encode("utf-8")).hexdigest()[:16],
    )
    written_at = utc_iso()
    append_manifest(
        {
            **result.as_dict(),
            "event": "write",
            "written_at": written_at,
            "columns": list(frame.columns),
        }
    )
    _update_dataset_manifest(result, list(frame.columns), written_at)
    LOG.info("Bronze write %s/%s rows=%s sha=%s", source, dataset, len(frame), digest[:12])
    return result


def append_manifest(record: dict[str, Any]) -> None:
    settings = get_settings()
    settings.quality_dir.mkdir(parents=True, exist_ok=True)
    path = settings.quality_dir / "ingestion_manifest.jsonl"
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, default=str) + "\n")


def bronze_glob(source: str, dataset: str) -> str:
    settings = get_settings()
    return str(settings.bronze_dir / source / dataset / "**" / "*.parquet").replace("\\", "/")


def read_bronze(source: str, dataset: str, columns: list[str] | None = None) -> pd.DataFrame:
    """Read the current Bronze snapshot for a dataset.

    Prefers the ``latest`` pointer (one file) so historical snapshots are not
    double counted. Falls back to every parquet file when no pointer exists
    (for example, partitioned writes). Globs are expanded with pathlib because
    pandas cannot expand ``**`` on Windows without fsspec.
    """
    settings = get_settings()
    root = settings.bronze_dir / source / dataset
    latest = sorted((root / "latest").glob("*.parquet"))
    files = latest or sorted(root.glob("**/*.parquet"))
    if not files:
        return pd.DataFrame(columns=columns or [])
    frames = [pd.read_parquet(path, columns=columns) for path in files]
    return pd.concat(frames, ignore_index=True)


def latest_snapshot(source: str, dataset: str) -> str | None:
    settings = get_settings()
    root = settings.bronze_dir / source / dataset
    if not root.exists():
        return None
    snaps = []
    for p in root.glob("snapshot_date=*"):
        snaps.append(p.name.split("=", 1)[1])
    return max(snaps) if snaps else None


@dataclass
class RunRecorder:
    source: str
    batch_id: str
    datasets: list[str]
    started_at: str
    rows: int = 0
    status: str = "running"
    error: str | None = None

    def add_rows(self, n: int) -> None:
        self.rows += int(n)


@contextmanager
def source_run(source: str, datasets: list[str]) -> Iterator[RunRecorder]:
    rec = RunRecorder(source, uuid.uuid4().hex[:12], datasets, utc_iso())
    LOG.info("START source=%s datasets=%s", source, ",".join(datasets))
    try:
        yield rec
        rec.status = "success"
    except Exception as exc:
        rec.status = "failed"
        rec.error = f"{type(exc).__name__}: {exc}"
        LOG.exception("FAILED source=%s", source)
        raise
    finally:
        append_manifest(
            {
                "event": "run",
                "source": rec.source,
                "batch_id": rec.batch_id,
                "datasets": rec.datasets,
                "started_at": rec.started_at,
                "finished_at": utc_iso(),
                "rows": rec.rows,
                "status": rec.status,
                "error": rec.error,
            }
        )
        LOG.info(
            "END source=%s status=%s rows=%s", rec.source, rec.status, rec.rows
        )
