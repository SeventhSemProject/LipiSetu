STAGE = uv run python -m lipisetu.pipeline.stages
URL ?= http://localhost:8000

.DEFAULT_GOAL := help
.PHONY: help setup lint test contracts check-contracts data index train-data baselines \
	methods eval all demo demo-check demo-check-local

help:              ## Show this list
	@grep -E '^[a-z-]+: +##' $(MAKEFILE_LIST) | sed -E 's/: +## /\t/' | expand -t 20

setup:             ## Install everything (CPU build of PyTorch)
	uv sync --all-extras

lint:              ## Check code style
	uv run ruff check .
	uv run ruff format --check .

test:              ## Run all tests
	uv run pytest -q

contracts:         ## Regenerate contracts/*.schema.json from the models
	uv run python -m lipisetu.contracts.files export

check-contracts:   ## Validate the examples and committed data
	uv run python -m lipisetu.contracts.files check contracts/examples $(wildcard data/samples data/benchmark)

data:              ## Download Wikipedia and build the passages
	$(STAGE) data

index:             ## Build word counts and search indexes
	$(STAGE) index

train-data:        ## Build the Method B training pairs
	$(STAGE) train-data

baselines:         ## Run the baseline retrievers on the benchmark
	$(STAGE) baselines

methods:           ## Run Methods A, B and C on the benchmark
	$(STAGE) methods

eval:              ## Build the result tables
	$(STAGE) eval

all:               ## Run every stage above, from raw data to results
	$(STAGE) all

demo:              ## Start the demo in Docker
	docker compose up --build

demo-check:        ## Test a running demo (URL=http://localhost:8000)
	uv run python tests/acceptance/check.py --url $(URL)

demo-check-local:  ## Test the engine without a server, with mock retrieval
	uv run python tests/acceptance/check.py --local
