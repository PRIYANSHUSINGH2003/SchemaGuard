# SchemaGuard

[![PyPI](https://img.shields.io/pypi/v/schemaguard)](https://pypi.org/project/schemaguard/)
[![Python](https://img.shields.io/pypi/pyversions/schemaguard)](https://pypi.org/project/schemaguard/)
[![CI](https://github.com/OWNER/REPO/actions/workflows/tests.yml/badge.svg)](https://github.com/OWNER/REPO/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**SchemaGuard is a data reliability and CI contract engine for Python data pipelines.** It profiles tabular data, detects common quality and leakage risks, generates reviewable cleaning scripts, creates JSON data contracts, and compares populations for schema and distribution drift.

> Status: early-stage, API may evolve. Profiling and PII detection are heuristic signals, not a substitute for security review, statistical validation, or a regulatory compliance control.

## Architecture

```text
     CSV / Parquet / JSON / DataFrame
                    |
                    v
       +--------------------------+
       | Deterministic Sampler    |  DuckDB reservoir / pandas fallback
       +--------------------------+
                    |
                    v
       +--------------------------+
       | Schema & Risk Profiler   |  types / nulls / PII / leakage / numeric text
       +--------------------------+
             |             |
             v             v
      +-------------+  +----------------+
      | Plan Engine |  | Contract Model |
      +-------------+  +----------------+
             |             |
             v             v
      +-------------+  +----------------+
      | Code Gen    |  | CI Check Gate  |
      | pandas      |  | DuckDB / JSON  |
      | Polars      |  +----------------+
      +-------------+          ^
             |                 |
             v                 |
      Clean output       +----------------+
                         | Drift / PSI    |
                         +----------------+
```

## 30-second quickstart

```bash
pip install "schemaguard[fast,cli]"
```

```python
import schemaguard

report = schemaguard.analyze("events.csv", target="churn")
print(report.to_json())

# Review the proposed changes before running the generated script.
generated = schemaguard.clean("events.csv", target="churn", engine="pandas")
generated.save("clean_events.py")

# Store a reusable contract and gate a future batch.
contract = report.contract()
contract.save("schema.json")
result = schemaguard.check("next_batch.csv", contract)
if not result.ok:
    raise SystemExit("Contract failed: " + "; ".join(result.failures))
```

DuckDB is optional. Install `schemaguard[fast]` for DuckDB-backed scans, Polars code generation, and PyArrow support. Without DuckDB, the sampler streams CSV and JSON Lines in chunks; pandas must materialize Parquet and standard JSON documents in the fallback path.

## Installation

```bash
pip install schemaguard                 # pandas API
pip install "schemaguard[fast]"          # DuckDB, Polars, PyArrow
pip install "schemaguard[cli]"           # Typer + Rich CLI
pip install "schemaguard[dev,fast,cli]"  # contributors
```

Python 3.10 or later is supported.

## Python API

### Profile a dataset

```python
from schemaguard import analyze

report = analyze("customers.parquet", target="renewed", n=10_000, random_state=42)
print(report.overview)
print(report.columns["email"])
print(report.warnings)
profile_json = report.to_json()
```

`ProfileReport` includes exact source row count (when available from the reader), sample-based column statistics, semantic types, null rates, cardinality, skewness, IQR outlier percentages, messy numeric-text detection, heuristic PII warnings, and optional single-feature target predictive scores.

### Generate cleaning code

```python
from schemaguard import clean

artifact = clean(
    "transactions.csv",
    target="fraud",
    engine="polars",       # or "pandas"
    output="cleaned.parquet",
    validate=True,
)
artifact.save("clean_transactions.py")
print(artifact.validation)
```

The generated script is standalone (it does not import SchemaGuard), but it requires its selected dataframe engine. The Polars script uses lazy scans and streaming sinks. Generated transformations are proposals: inspect the comments and plan before applying them to production data. Parity validation checks sample row and column shape against the package's pandas reference execution; it is not a proof of business correctness.

### Create and check a data contract

```python
from schemaguard import analyze, check
from schemaguard.contract import DataContract

contract = analyze("training.csv").contract()
contract.save("schema.json")

loaded = DataContract.load("schema.json")
result = check("incoming.csv", loaded)
print(result.ok, result.failures)

# Produce a portable CI entry point (pandas required; parquet needs an engine).
loaded.export_ci_script("check_contract.py")
```

When DuckDB is installed and the source is a file, the package checks schema metadata and computes row-level contract aggregates in one DuckDB scan. The pandas fallback loads the input into memory. Numeric bounds are inferred from the sample's 1st and 99th percentiles; categories are constrained to observed values when the profile can enumerate them.

### Compare distributions

```python
from schemaguard import compare

drift = compare("baseline.csv", "this_week.csv")
print(drift.to_dict())
```

PSI thresholds are interpreted as `< 0.10` stable, `0.10–0.25` moderate, and `>= 0.25` major drift. PSI is a screening statistic; choose bins and thresholds appropriate to the business process.

## CLI reference

Install the CLI extra with `pip install "schemaguard[cli]"`.

| Command | Purpose | Example |
|---|---|---|
| `analyze` | Profile schema and quality signals | `schemaguard analyze data.csv --target churn` |
| `clean` | Generate a standalone cleaner | `schemaguard clean data.csv --engine polars -o clean.py` |
| `contract` | Save a JSON contract | `schemaguard contract data.csv -o schema.json` |
| `check` | Enforce a contract (exit 1 on failure) | `schemaguard check new_data.csv --contract schema.json` |
| `drift` | Compare schema and population distributions | `schemaguard drift baseline.csv current.csv` |
| `sample` | Print a deterministic sample | `schemaguard sample data.csv --n 20` |

## Benchmark status

No reproducible benchmark numbers are published yet. Performance depends on file format, storage, compression, row width, DuckDB version, and sample size; the table below records the current benchmark scope without claiming unmeasured speedups.

| Workload | Execution path | Published result | Notes |
|---|---|---:|---|
| CSV sampling | DuckDB reservoir | Not benchmarked | Intended bounded-memory file scan |
| CSV fallback | pandas chunked reservoir | Not benchmarked | Chunk size defaults to 100,000 rows |
| Parquet sampling | DuckDB scan or pandas fallback | Not benchmarked | Fallback requires a pandas Parquet engine and materializes the file |
| Contract validation | DuckDB aggregate scan | Not benchmarked | Schema metadata plus one row-level aggregate scan |
| Cleaning code | pandas / Polars lazy streaming | Not benchmarked | Compare representative data and hardware before selecting an engine |

Contributions that add a repeatable benchmark harness and publish hardware/software metadata are welcome.

## Development

```bash
git clone https://github.com/OWNER/REPO.git
cd schemaguard
python -m pip install -e ".[dev,fast,cli]"
ruff check .
pytest
python -m build
python -m twine check dist/*
```

The GitHub Actions workflow runs Ruff and pytest on Python 3.10, 3.11, and 3.12. Replace `OWNER/REPO` in the badges and clone command after creating the upstream repository.

## Design notes and limitations

- PII matching is heuristic and sample-based. False positives and false negatives are possible; avoid treating it as a data-loss-prevention boundary.
- Leakage scoring is a single-feature screen, not a causal analysis or cross-validated model evaluation.
- Contracts inferred from samples are not automatically production policy. Review percentile bounds, allowed categories, null tolerances, and identifier handling.
- Cleaning plans can drop identifiers, high-missing columns, or leakage candidates. Generated code is intentionally reviewable and should be checked into version control only after human review.
- Drift statistics use deterministic samples for large sources. Drift findings should be interpreted alongside row counts, seasonality, and domain context.

## License

SchemaGuard is distributed under the [MIT License](LICENSE).
