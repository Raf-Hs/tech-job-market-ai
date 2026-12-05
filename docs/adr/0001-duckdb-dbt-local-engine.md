# ADR 0001: DuckDB + dbt-duckdb as the validated local engine

## Status
Accepted (2026-12-04).

## Context
The project needs a warehouse that runs reproducibly on a laptop, in CI and in a
container, without cloud credentials. The build environment had no Docker daemon
and no Java runtime, so Spark could not be executed locally. The analytical data
is small by big-data standards (under one million Bronze rows).

## Decision
Use DuckDB as the warehouse and dbt-duckdb as the transformation engine. Keep
Spark and Delta Lake as a documented scale-out path (`spark/`), and PostgreSQL as
the Airflow metadata database in the Compose stack.

## Consequences
- The whole pipeline runs in one process with a single-file warehouse, which makes
  tests and the dashboard trivial to run.
- No distributed execution: the Spark job is provided but unverified here.
- DuckDB SQL is close to PostgreSQL, so models port with minor changes.
- Concurrency is limited to one writer; the dashboard opens read-only.
