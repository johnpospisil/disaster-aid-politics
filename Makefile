.PHONY: ref-thresholds setup test lint ingest-fema ingest-noaa ingest-ref build models figures report app validate dataset site all clean

UV := uv run

setup:
	uv sync

test:
	$(UV) pytest -q

lint:
	$(UV) ruff check src tests

ingest-fema:
	$(UV) python -m dap.ingest.openfema

ingest-noaa:
	$(UV) python -m dap.ingest.noaa_storms

ref-thresholds:
	$(UV) python scripts/build_pc_thresholds.py

ingest-ref:
	$(UV) python -m dap.ingest.thresholds
	$(UV) python -m dap.ingest.population
	$(UV) python -m dap.ingest.elections

build:
	$(UV) python -m dap.build.requests
	$(UV) python -m dap.build.damage
	$(UV) python -m dap.build.politics

models:
	$(UV) python -m dap.models.approval
	$(UV) python -m dap.models.aid_ppml
	$(UV) python -m dap.models.timing
	$(UV) python -m dap.models.threshold_rd
	$(UV) python -m dap.models.robustness
	$(UV) python -m dap.models.expected

figures:
	$(UV) python -m dap.viz.figures
	$(UV) python -m dap.viz.maps

report:
	JUPYTER_PATH=$(CURDIR)/report/jupyter uv run quarto render report/index.qmd

all: ingest-fema ingest-noaa ingest-ref build models figures report app validate dataset site

clean:
	rm -rf data/interim/* data/processed/* reports/figures/* reports/tables/*

app:
	$(UV) python -m dap.viz.explorer

validate:
	$(UV) python -m dap.validate

dataset:
	$(UV) python -m dap.release

site:
	python3 src/dap/site.py
