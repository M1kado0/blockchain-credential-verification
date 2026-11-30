# Blockchain credential verification for Kazakhstan education

CSCI 435 Research Track, Nazarbayev University

## Current status

The repository contains the contracts, the command-line demo, the benchmark scripts,
and a local demo site (`uv run python -m src.backend`, then http://127.0.0.1:8000/).
The paper is in progress under `paper/`. The team's annotated bibliography exists outside this
repository.

## Research question

How do batch size and revocation workload affect the gas trade-off between
individual and Merkle-batched credential registration under the same issuer policy?

The intended output is a tested command-line prototype and reproducible comparison,
not a national deployment. The novelty claim is provisional until checked against
the required course readings. See [two-page proposal](docs/proposal.pdf)
## Where everything belongs

| Path | Purpose | Status |
|---|---|---|
| `docs/proposal.pdf` | Two-page Stage 3 proposal | Draft for instructor review |
| `paper/` | Final 10-15-page LaTeX paper and bibliography | In progress |
| `src/` | Contracts, synthetic data and experiment scripts | Implemented (T-1) |
| `tests/` | Functional/security tests | Implemented (T-1) |
| `data/` | Synthetic inputs, raw CSV and environment metadata | Implemented (T-1) |
| `figures/` | Script-generated vector figures | Implemented (T-1) |
| `notebooks/` | Optional exploratory analysis | Implemented (T-1) |

## Install and run

Run from a clean clone (Python 3.12, Node.js 20 or newer, [uv](https://docs.astral.sh/uv/)):

```bash
uv sync
npm ci --ignore-scripts
npm run compile
uv run pytest tests -q
uv run python -m src.demo
```

Reproduce the full benchmark and figures from the same clone (no arguments runs the
full workload in [the protocol](docs/EXPERIMENT_PROTOCOL.md); expect a long run):

```bash
uv run python -m src.benchmark              # writes data/raw/benchmark.csv and .metadata.json
uv run python -m src.generate_figures       # writes figures/*.pdf and figures/summary.csv
```

A fast pilot uses `uv run python -m src.benchmark --sizes 1 3 7 8 --fractions 0 0.01 0.10 0.50 --repeats 2 --output data/pilot/benchmark-pilot.csv`. The `--output` flag keeps the pilot away from the full `data/raw/benchmark.csv`.

Regenerate the paper tables and supplementary figures from the existing datasets:

```bash
uv run python -m src.make_fit_table         # writes paper/tables/fit.tex
uv run python -m src.make_table1            # reads figures/summary.csv, writes paper/tables/table1.tex
uv run python -m src.make_revoke_figure     # writes figures/revoke_batch.pdf
uv run python -m src.make_verify_figure     # writes figures/verify_batch.pdf
```

The fit table and verification figure read `data/raw/benchmark.csv`. The revocation
figure also needs `data/raw/revoke_batch.csv`, produced by
`uv run python -m src.benchmark_revoke_batch`. Generate `figures/summary.csv` with
`src.generate_figures` before running `src.make_table1`. These generators leave the
input datasets unchanged.

The cost-model coefficients are fixed representative constants introduced verbatim
in commit `fbb0d96`. The available history records no fitting or selection procedure,
so their unique historical derivation cannot be established. `src.make_fit_table`
documents comparisons with the current CSV and evaluates the unchanged constants.
It retains all 36 nominal `(n, r)` configurations, including those that share
`k = floor(r*n)`, and uses the realized share `s = k/n`. Each measured value is
the mean of five repeats. Batch error is
`100 * abs(measured_mean - model) / measured_mean`, computed before display rounding.

## Run the site

```bash
uv run python -m src.backend
```

Open http://127.0.0.1:8000/ in a browser.

## Contributions and attribution

Each person commits real work through their own account using the actual date.
