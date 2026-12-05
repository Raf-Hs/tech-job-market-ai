"""Scale-out Silver job: O*NET ratings -> SOC feature table.

This mirrors the dbt model ``int_onet_soc_features`` for deployments where the
Bronze layer is too large for DuckDB. It reads Bronze Parquet from the data lake
and writes a Delta table to the Silver layer.

Run inside the Spark container (see spark/Dockerfile):

    spark-submit --packages io.delta:delta-spark_2.12:3.2.0 \
        /opt/jobs/onet_silver_features.py \
        --bronze /data/bronze --silver /data/lakehouse/silver

Local execution was not validated in the build environment because no Java
runtime is installed; the dbt/DuckDB implementation is the validated path.
"""

from __future__ import annotations

import argparse

from pyspark.sql import SparkSession, functions as F


def build_session(app_name: str = "onet-silver-features") -> SparkSession:
    return (
        SparkSession.builder.appName(app_name)
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .config("spark.sql.shuffle.partitions", "16")
        .getOrCreate()
    )


def read_bronze(spark: SparkSession, bronze: str, dataset: str):
    return spark.read.parquet(f"{bronze}/onet/{dataset}/latest/*.parquet")


def soc_features(spark: SparkSession, bronze: str):
    skills = read_bronze(spark, bronze, "skills").select(
        F.col("soc_code"),
        F.col("`Element ID`").alias("element_id"),
        F.col("`Element Name`").alias("element_name"),
        F.col("`Scale ID`").alias("scale_id"),
        F.col("`Data Value`").cast("double").alias("data_value"),
    )
    activities = read_bronze(spark, bronze, "work_activities").select(
        F.col("soc_code"),
        F.col("`Element ID`").alias("element_id"),
        F.col("`Element Name`").alias("element_name"),
        F.col("`Scale ID`").alias("scale_id"),
        F.col("`Data Value`").cast("double").alias("data_value"),
    )
    context = read_bronze(spark, bronze, "work_context").select(
        F.col("soc_code"),
        F.col("`Element ID`").alias("element_id"),
        F.col("`Element Name`").alias("element_name"),
        F.col("`Scale ID`").alias("scale_id"),
        F.col("`Data Value`").cast("double").alias("data_value"),
    )
    ratings = skills.unionByName(activities).unionByName(context).where(
        F.col("data_value").isNotNull() & F.col("soc_code").isNotNull()
    )

    cognitive_ids = [
        "4.A.2.a.4", "4.A.2.a.2", "4.A.2.b.1", "4.A.2.b.4", "4.A.2.b.6",
        "2.A.2.a", "2.B.2.i", "2.A.1.e", "2.B.4.g",
    ]
    routine_ids = ["4.C.3.b.7", "4.C.3.d.3", "4.C.3.b.2"]

    cognitive = (
        ratings.where((F.col("scale_id") == "IM") & F.col("element_id").isin(cognitive_ids))
        .groupBy("soc_code")
        .agg((F.avg("data_value") / 5.0).alias("cognitive_profile"))
    )
    routine = (
        ratings.where((F.col("scale_id") == "CX") & F.col("element_id").isin(routine_ids))
        .groupBy("soc_code")
        .agg((F.avg("data_value") / 5.0).alias("routine_intensity"))
    )

    tasks = read_bronze(spark, bronze, "tasks").groupBy("soc_code").agg(
        F.count("*").alias("task_count"),
        F.sum(F.when(F.col("`Task Type`") == "Core", 1).otherwise(0)).alias("core_task_count"),
    )
    tech = read_bronze(spark, bronze, "technology_skills").groupBy("soc_code").agg(
        F.countDistinct("`Commodity Title`").alias("technology_skill_count"),
        F.sum(F.when(F.upper(F.col("`Hot Technology`")) == "Y", 1).otherwise(0)).alias("hot_technology_count"),
    )

    return (
        cognitive.join(routine, "soc_code", "full_outer")
        .join(tasks, "soc_code", "left")
        .join(tech, "soc_code", "left")
        .withColumn("_silver_built_at", F.current_timestamp())
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bronze", default="/data/bronze")
    parser.add_argument("--silver", default="/data/lakehouse/silver")
    args = parser.parse_args()

    spark = build_session()
    df = soc_features(spark, args.bronze)
    (
        df.write.format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .save(f"{args.silver}/onet_soc_features")
    )
    print(f"Wrote {df.count()} SOC feature rows to {args.silver}/onet_soc_features")
    spark.stop()


if __name__ == "__main__":
    main()
