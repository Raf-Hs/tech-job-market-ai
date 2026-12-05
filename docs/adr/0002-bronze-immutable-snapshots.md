# ADR 0002: Immutable Bronze snapshots with an atomic latest pointer

## Status
Accepted (2026-12-04).

## Context
Sources change, APIs fail and analyses must be reproducible. Overwriting raw
files destroys the ability to explain a past result. Downstream dbt models also
need a stable input path.

## Decision
Every ingestion writes an immutable batch directory
(`snapshot_date=.../part-000.parquet`), a per-dataset `_manifest.json`, and an
append-only global manifest. A `latest/part-000.parquet` pointer is published by
copying to a temporary file and atomically replacing the target. dbt sources read
`latest/*.parquet`.

## Consequences
- Reruns are safe and idempotent at the snapshot level; a failed write never
  corrupts the pointer.
- Disk usage grows with history. A retention/compaction policy is on the roadmap.
- Consumers that need history can read snapshot directories; consumers that need
  the current state read `latest`.
- The global manifest is append-only and can be replayed for lineage.
