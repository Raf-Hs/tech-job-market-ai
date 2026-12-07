# Convenience targets for the local pipeline. On Windows use Git Bash or WSL.
PYTHON ?= python
DBT ?= $(PYTHON) -m dbt.cli.main
DBT_FLAGS = --project-dir dbt_project --profiles-dir dbt_project

.PHONY: help install ingest dbt exports dashboard test test-unit docs freshness forecast reports analyze all clean

help:
	@echo "install   create the environment and install dependencies"
	@echo "ingest    download sources into Bronze"
	@echo "dbt       build and test the warehouse"
	@echo "exports   write Gold marts to data/exports"
	@echo "dashboard run Streamlit on :8501"
	@echo "test      run the full Pytest suite"
	@echo "test-unit run unit tests only (no warehouse needed)"
	@echo "docs      regenerate DATA_SOURCES.md and DATA_DICTIONARY.md"
	@echo "all       ingest + dbt + exports"

install:
	$(PYTHON) -m pip install -r requirements.txt

ingest:
	$(PYTHON) scripts/run_pipeline.py --source all --continue-on-error

dbt:
	$(DBT) build $(DBT_FLAGS)

exports:
	$(PYTHON) scripts/export_outputs.py

dashboard:
	$(PYTHON) -m streamlit run dashboard/app.py

test:
	$(PYTHON) -m pytest -q

test-unit:
	$(PYTHON) -m pytest -q -m "not integration"

docs:
	$(PYTHON) scripts/generate_docs.py

freshness:
	$(PYTHON) scripts/check_freshness.py

forecast:
	$(PYTHON) scripts/run_forecasts.py

reports:
	$(PYTHON) scripts/analytics.py --finding all

analyze:
	$(PYTHON) scripts/run_exposure_analysis.py

all: ingest dbt exports

clean:
	rm -rf dbt_project/target dbt_project/logs .pytest_cache
