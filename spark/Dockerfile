# Spark / Delta scale-out image
#
# The local build environment has no Java runtime, so this path is provided for
# containerized scale-out and was not executed locally. The validated local
# engine is DuckDB + dbt.
FROM bitnami/spark:3.5

USER root
RUN mkdir -p /opt/jobs /data
COPY spark/jobs /opt/jobs
WORKDIR /opt/jobs

ENV PYSPARK_PYTHON=python3
CMD ["/bin/bash"]
