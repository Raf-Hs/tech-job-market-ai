# Spark / Delta Lake scale-out path

The validated local engine for this project is **DuckDB + dbt-duckdb** because the
build environment has no Docker daemon and no Java runtime. Spark and Delta Lake
are kept as the scale-out path for larger Bronze volumes.

## What is here

- `jobs/onet_silver_features.py` -- PySpark job that reads O*NET Bronze Parquet
  and writes a Delta Silver table (`onet_soc_features`). It mirrors the dbt model
  `int_onet_soc_features`.
- `Dockerfile` -- Spark image with the job mounted.

## How to run (requires Docker)

```bash
docker build -f spark/Dockerfile -t tech-jobs-spark .
docker run --rm -v "$PWD/data:/data" tech-jobs-spark \
  spark-submit --packages io.delta:delta-spark_2.12:3.2.0 \
  /opt/jobs/onet_silver_features.py --bronze /data/bronze --silver /data/lakehouse/silver
```

## Status

Not executed in this environment: Java is not installed and Docker is
unavailable. The dbt/DuckDB implementation of the same transformation is
executed and tested (`dbt build`, 111 nodes passing).
