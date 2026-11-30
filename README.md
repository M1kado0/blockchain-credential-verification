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
the required course readings. See [two-page proposal](docs/proposal.pdf).

## Where everything belongs

| Path | Purpose |
|---|---|
| `docs/proposal.pdf` | Two-page Stage 3 proposal |
| `paper/` | LaTeX paper (`csci_435_RP.pdf`) |
| `src/` | Contracts, synthetic data and experiment scripts |
| `tests/` | Functional/security tests |
| `data/` | Synthetic inputs, raw CSV and environment metadata |
| `figures/` | Script-generated vector figures |
| `notebooks/` | Optional exploratory analysis |

## Install and run

Run from the repository root of a clean clone (Python 3.12, Node.js 20 or newer,
[uv](https://docs.astral.sh/uv/)):

```bash
uv sync
npm ci --ignore-scripts
npm run compile
uv run pytest tests -q
uv run python -m src.demo
```

The demo uses a local EthereumTester/PyEVM chain without a wallet or API key.
Expected results: `valid_document` and `batch_valid` are true;
`tampered_document`, `revoked_document` and `batch_after_revocation` are false.

Reproduce the full benchmark and figures from the same clone (no arguments runs the
full workload in [the protocol](docs/EXPERIMENT_PROTOCOL.md); expect a long run):

```bash
uv run python -m src.benchmark              # writes data/raw/benchmark.csv and .metadata.json
uv run python -m src.benchmark_revoke_batch # writes data/raw/revoke_batch.csv and .metadata.json
uv run python -m src.generate_figures       # writes figures/*.pdf and figures/summary.csv
```

Both benchmarks default to seed 42, sizes 1, 3, 7, 8, 31, 32, 127, 128 and 512,
and five repeats. The main benchmark uses fractions 0, 0.01, 0.10 and 0.50;
the separate whole-batch benchmark compares one batch revocation with revoking
every leaf. Each CSV has a sibling `.metadata.json` recording the UTC date,
workload, package versions, compiler settings, Git revision and CSV hash.
The main benchmark metadata also records the compiler version and source hashes.
Local call timings depend on the machine; they are not public-network latency.

A fast pilot uses `uv run python -m src.benchmark --sizes 1 3 7 8 --fractions 0 0.01 0.10 0.50 --repeats 2 --output data/pilot/benchmark-pilot.csv`. The `--output` flag keeps the pilot away from the full `data/raw/benchmark.csv`.

Regenerate the paper tables and supplementary figures from the existing datasets:

```bash
uv run python -m src.make_fit_table         # writes paper/tables/fit.tex
uv run python -m src.make_table1            # reads figures/summary.csv, writes paper/tables/table1.tex
uv run python -m src.make_revoke_figure     # writes figures/revoke_batch.pdf
uv run python -m src.make_verify_figure     # writes figures/verify_batch.pdf
```

The fit table and verification figure read `data/raw/benchmark.csv`. The revocation
figure reads both raw CSVs, so run the whole-batch benchmark above if its input is
absent. Generate `figures/summary.csv` with `src.generate_figures` before running
`src.make_table1`. The summary covers every measured size and actual revoked count,
with means and sample standard deviations. The paper's compressed `table1.tex`
keeps sizes 1, 8, 32, 128 and 512 and reports means only.
These generators leave the input datasets unchanged.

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

## Security boundaries

Document commitments use standard `hashlib.sha256` over
`"RK-ACADEMIC-CREDENTIAL-V1"`, a zero byte, the 32-byte salt and exact document
bytes. Actual packaging uses `secrets.token_bytes(32)` for salt and identifier;
deterministic randomness is for synthetic experiments only. Salts stay off-chain
in the credential package. Merkle leaves double-hash the ABI-encoded
`(address, bytes32, bytes32, bytes32)` tuple of issuer, batch ID, credential ID and
commitment with Keccak-256. Nodes hash sorted pairs and duplicate odd siblings.
These are prototype integrity checks, not a production security audit or proof
that a degree is genuine. See [security and deployment boundaries](docs/SECURITY_AND_DEPLOYMENT.md).

## Reused code and licenses

The baseline import `bbdbf16` and its README identify the course bundle
`rk-credential-verification` as the source of the original contracts, Python
tooling, tests, build scripts and measurements. That README declares an
AI-generated origin. The import includes the MIT [LICENSE](LICENSE);
independent upstream authorship beyond that repository record is unverified.
Later extensions are recorded in Git history.

Declared libraries and compiler, checked against installed package license
metadata and notices:

| Dependency | Version | License |
|---|---|---|
| web3.py (`web3`) | 7.13.0 | MIT |
| eth-tester | 0.13.0b1 | MIT |
| py-evm | 0.12.1b1 | MIT |
| NumPy | 2.2.6 | BSD-3-Clause; bundled components have additional notices |
| Matplotlib | 3.10.3 | Matplotlib license agreement (PSF-based) |
| pytest | 8.4.2 | MIT |
| solc-js (`solc` npm package) | 0.8.24 | MIT |

Python dependency versions are pinned in [pyproject.toml](pyproject.toml) and [uv.lock](uv.lock);
the compiler dependency is pinned in [package-lock.json](package-lock.json).
Transitive dependencies and bundled components retain their own licenses;
consult the installed distributions' license notices. The project's MIT license
does not replace those notices.

## Contributions and attribution

Each person commits real work through their own account using the actual date.
The [requirements](docs/requirements.md) also require reuse attribution in the
paper. This README does not establish second-machine reproduction, literature
novelty, submission proof or completion of the other project acceptance criteria.
