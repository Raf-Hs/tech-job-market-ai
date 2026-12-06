"""Airflow DAG for the AI technology job market pipeline.

The DAG orchestrates the same CLI entry points used locally:

    bronze ingestion -> dbt build (silver + gold + tests) -> exports -> quality gate

It is intentionally thin: business logic lives in ``scripts/run_pipeline.py`` and
the dbt project, so the DAG can be reasoned about and tested without Airflow.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator

PROJECT_DIR = "/opt/tech-job-market"
PYTHON = "python"
DBT = f"{PYTHON} -m dbt.cli.main"

default_args = {
    "owner": "data-engineering",
    "depends_on_past": False,
    "email_on_failure": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=10),
}

with DAG(
    dag_id="tech_job_market_ai",
    description="Ingest labour-market sources, build the dbt warehouse and export marts",
    default_args=default_args,
    start_date=datetime(2026, 1, 1),
    schedule="@monthly",
    catchup=False,
    max_active_runs=1,
    tags=["tech-jobs", "ai", "dbt", "medallion"],
    doc_md=__doc__,
) as dag:
    ingest_bronze = BashOperator(
        task_id="ingest_bronze",
        bash_command=(
            f"cd {PROJECT_DIR} && "
            f"{PYTHON} scripts/run_pipeline.py --source all --continue-on-error "
            f"--json-report data/quality/ingestion_report.json"
        ),
        execution_timeout=timedelta(hours=3),
    )

    check_freshness = BashOperator(
        task_id="check_freshness",
        bash_command=f"cd {PROJECT_DIR} && {PYTHON} scripts/check_freshness.py",
    )

    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command=(
            f"cd {PROJECT_DIR} && "
            f"{DBT} build --project-dir dbt_project --profiles-dir dbt_project"
        ),
        execution_timeout=timedelta(hours=2),
    )

    export_marts = BashOperator(
        task_id="export_marts",
        bash_command=f"cd {PROJECT_DIR} && {PYTHON} scripts/export_outputs.py",
    )

    run_forecast = BashOperator(
        task_id="run_forecast",
        bash_command=f"cd {PROJECT_DIR} && {PYTHON} scripts/run_forecasts.py",
    )

    run_exposure_analysis = BashOperator(
        task_id="run_exposure_analysis",
        bash_command=f"cd {PROJECT_DIR} && {PYTHON} scripts/run_exposure_analysis.py",
    )

    collect_quality = BashOperator(
        task_id="collect_dbt_quality",
        bash_command=f"cd {PROJECT_DIR} && {PYTHON} scripts/obs.py collect-dbt",
    )

    detect_anomalies = BashOperator(
        task_id="detect_anomalies",
        bash_command=f"cd {PROJECT_DIR} && {PYTHON} scripts/obs.py detect",
    )

    def _quality_gate(**context) -> None:
        import duckdb

        db = f"{PROJECT_DIR}/data/warehouse/tech_jobs.duckdb"
        con = duckdb.connect(db, read_only=True)
        try:
            failures = con.execute(
                "select count(*) from main_gold.mart_data_quality where status = 'fail'"
            ).fetchone()[0]
            if failures:
                raise ValueError(f"{failures} data quality checks failed")
            rows = con.execute(
                "select count(*) from main_gold.mart_executive_kpis"
            ).fetchone()[0]
            print(json.dumps({"quality_failures": failures, "kpis": rows}))
        finally:
            con.close()

    quality_gate = PythonOperator(
        task_id="quality_gate",
        python_callable=_quality_gate,
    )

    ingest_bronze >> check_freshness >> dbt_build >> run_forecast >> run_exposure_analysis \
        >> collect_quality >> detect_anomalies >> export_marts >> quality_gate
