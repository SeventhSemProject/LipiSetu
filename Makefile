.PHONY: setup lint test contracts check-contracts

setup:            ## Install the locked environment
	uv sync

lint:             ## Check style
	uv run ruff check .
	uv run ruff format --check .

test:             ## Run all tests
	uv run pytest -q

contracts:        ## Regenerate contracts/*.schema.json from the models
	uv run python -m lipisetu.contracts.files export

check-contracts:  ## Validate the examples and committed samples
	uv run python -m lipisetu.contracts.files check contracts/examples $(wildcard data/samples)
