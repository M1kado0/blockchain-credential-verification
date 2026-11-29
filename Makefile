.PHONY: install compile test demo benchmark figures reproduce foundry-test
install:
	uv sync
	npm ci --ignore-scripts
compile:
	npm run compile
test: compile
	uv run pytest tests -q
foundry-test:
	forge test -vv
demo: compile
	uv run python -m src.demo
benchmark: compile
	uv run python -m src.benchmark
figures:
	uv run python -m src.generate_figures
reproduce: test demo benchmark figures
