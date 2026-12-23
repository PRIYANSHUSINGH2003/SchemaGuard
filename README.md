# SchemaGuard

[![PyPI](https://img.shields.io/pypi/v/schemaguard-engine)](https://pypi.org/project/schemaguard-engine/)
[![Python](https://img.shields.io/pypi/pyversions/schemaguard-engine)](https://pypi.org/project/schemaguard-engine/)
[![Tests](https://github.com/PRIYANSHUSINGH2003/schemaguard/actions/workflows/tests.yml/badge.svg)](https://github.com/PRIYANSHUSINGH2003/schemaguard/actions/workflows/tests.yml)
[![Docs](https://github.com/PRIYANSHUSINGH2003/schemaguard/actions/workflows/docs.yml/badge.svg)](https://github.com/PRIYANSHUSINGH2003/schemaguard/actions/workflows/docs.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Data reliability and CI contract engine for Python pipelines.** SchemaGuard profiles tabular datasets, surfaces data-quality and privacy signals, generates reviewable cleaning scripts, creates JSON data contracts, and detects schema and population drift.

> **Project status:** early alpha (`0.1.0`). PII and leakage detection are heuristic signals. Inferred contracts and generated cleaning operations require human review before production use.

**[Documentation website](https://priyanshusingh2003.github.io/schemaguard/) · [Source code](https://github.com/PRIYANSHUSINGH2003/schemaguard) · [Issues](https://github.com/PRIYANSHUSINGH2003/schemaguard/issues) · [PyPI](https://pypi.org/project/schemaguard-engine/)**

## Why this package name?

The PyPI distribution name `schemaguard` already belongs to another project. To avoid a distribution and Python import-namespace collision, this project publishes as **`schemaguard-engine`** and imports as **`schemaguard_engine`**. The product name remains SchemaGuard. Confirm the availability of `schemaguard-engine` in PyPI when creating the project; a search result is not a reservation.

## Architecture

```text
 CSV / Parquet / JSON / DataFrame
                |
                v
     +--------------------------+
     | Deterministic Sampler    |  DuckDB / pandas fallback
     +--------------------------+
                |
                v
     +--------------------------+
     | Schema & Risk Profiler   |  types / nulls / PII / leakage
     +--------------------------+
          |               |
          v               v
   +-------------+  +----------------+
   | Plan Engine |  | JSON Contract  |
   +-------------+  +----------------+
          |               |
          v               v
   +-------------+  +----------------+
   | Code Gen    |  | CI Check Gate  |
   | pandas      |  | exit status    |
   | polars      |  +----------------+
   +-------------+          ^
          |                 |
          v          +----------------+
    Clean output     | Schema / PSI   |
                     | Drift Engine   |
                     +----------------+
```

## 30-second quickstart

```bash
python -m pip install "schemaguard-engine[fast,cli]"
```

```python
from schemaguard_engine import analyze, check, clean
from schemaguard_engine.contract import DataContract

# Profile a source and inspect its quality signals.
report = analyze("events.csv", target="churn", n=5_000, random_state=42)
print(report.to_json())
print(report.warnings)

# Generate a reviewable standalone cleaner.
artifact = clean("events.csv", target="churn", engine="pandas", validate=True)
artifact.save("clean_events.py")

# Persist the expected contract and gate the next batch.
contract = report.contract()
contract.save("schema.json")
result = check("next_batch.csv", DataContract.load("schema.json"))
if not result.ok:
    raise SystemExit("Contract failed: " + "; ".join(result.failures))
```

## Capabilities

| Area | What it does |
|---|---|
| Sampling | Deterministic sampling from CSV, Parquet, JSON, or an in-memory DataFrame; DuckDB fast path when installed |
| Profiling | Semantic types, missingness, cardinality, skewness, IQR outliers, duplicate share, numeric text, and heuristic PII signals |
| Target checks | Single-feature predictive strength as a leakage screening signal |
| Cleaning planner | Ordered, engine-neutral steps tagged with risk, confidence, and explanation |
| Code generation | Standalone Pandas and Polars scripts with inline rationale and sample parity checks |
| Contracts | JSON contracts with type, null-rate, percentile, non-negative, and categorical expectations |
| CI gate | Contract checks that report failures and return a non-zero CLI exit status |
| Drift | Added/removed columns, type changes, null-rate spikes, and PSI distribution comparison |
| CLI | `analyze`, `clean`, `contract`, `check`, `drift`, and `sample` commands |

## Installation

```bash
# Core Python API
python -m pip install schemaguard-engine

# DuckDB, Polars, and PyArrow integrations
python -m pip install "schemaguard-engine[fast]"

# Typer + Rich command line
python -m pip install "schemaguard-engine[cli]"

# Contributor environment
python -m pip install -e ".[dev,fast,cli,docs]"
```

Python 3.10 or later is supported.

## Python API

### Profile a dataset

```python
from schemaguard_engine import analyze

report = analyze("customers.parquet", target="renewed", n=10_000, random_state=42)
print(report.overview)
print(report.columns["email"])
print(report.warnings)
```

### Generate cleaning code

```python
from schemaguard_engine import clean

artifact = clean(
    "transactions.csv",
    target="fraud",
    engine="polars",  # or "pandas"
    output="cleaned.parquet",
    validate=True,
)
artifact.save("clean_transactions.py")
print(artifact.validation)
```

The generated script does not import SchemaGuard, but it does require its selected dataframe engine. Parity validation checks sample-level row and column shape against a Pandas reference; it is not a proof of full-file or business-rule correctness.

### Create and check a data contract

```python
from schemaguard_engine import analyze, check
from schemaguard_engine.contract import DataContract

contract = analyze("training.csv").contract()
contract.save("schema.json")

loaded = DataContract.load("schema.json")
result = check("incoming.csv", loaded)
if not result.ok:
    print("Contract violations:", result.failures)
```

### Compare populations

```python
from schemaguard_engine import compare

report = compare("baseline.csv", "this_week.csv")
print(report.to_dict())
```

Default PSI bands are `< 0.10` stable, `0.10–0.25` moderate, and `>= 0.25` major drift. Calibrate thresholds for your data and business context.

## CLI reference

Install with `python -m pip install "schemaguard-engine[cli]"`.

| Command | Purpose | Example |
|---|---|---|
| `schemaguard-engine analyze` | Profile data quality and schema signals | `schemaguard-engine analyze data.csv --target churn` |
| `schemaguard-engine clean` | Generate a standalone cleaning script | `schemaguard-engine clean data.csv --engine polars -o clean.py` |
| `schemaguard-engine contract` | Write a JSON contract | `schemaguard-engine contract data.csv -o schema.json` |
| `schemaguard-engine check` | Enforce a contract; exits non-zero on failure | `schemaguard-engine check new_data.csv --contract schema.json` |
| `schemaguard-engine drift` | Compare schema and distribution drift | `schemaguard-engine drift baseline.csv current.csv` |
| `schemaguard-engine sample` | Print a deterministic sample | `schemaguard-engine sample data.csv --n 20` |

The shorter alias `sguard` is installed alongside `schemaguard-engine`.

## Performance and benchmark status

No benchmark numbers are published yet. We prefer reproducible measurements with hardware, storage, dependency versions, file shape, and commands recorded over unsupported speed claims.

| Workload | Execution path | Published result | Notes |
|---|---|---:|---|
| CSV sampling | DuckDB scan or pandas chunked fallback | Not benchmarked | Fallback maintains a bounded reservoir sample |
| Parquet sampling | DuckDB scan or pandas fallback | Not benchmarked | Fallback requires a Parquet engine and materializes the data |
| Contract validation | DuckDB aggregate scan or pandas fallback | Not benchmarked | Check the documented fallback memory behavior |
| Cleaning | Pandas / Polars lazy and streaming APIs | Not benchmarked | Validate on representative files before choosing an engine |
| PSI drift | Sampled profile comparison | Not benchmarked | Results depend on sample size and binning |

## Documentation

The full documentation site includes [getting started](https://priyanshusingh2003.github.io/schemaguard/getting-started/), [profiling](https://priyanshusingh2003.github.io/schemaguard/guides/profiling/), [cleaning](https://priyanshusingh2003.github.io/schemaguard/guides/cleaning/), [contracts](https://priyanshusingh2003.github.io/schemaguard/guides/contracts/), [drift](https://priyanshusingh2003.github.io/schemaguard/guides/drift/), and [release instructions](https://priyanshusingh2003.github.io/schemaguard/maintainers/releasing/).

## Development

```bash
git clone https://github.com/PRIYANSHUSINGH2003/schemaguard.git
cd schemaguard
python -m venv .venv
# Activate your virtual environment, then:
python -m pip install -e ".[dev,fast,cli,docs]"
ruff check .
pytest
python -m build
python -m twine check dist/*
zensical build --clean
```

GitHub Actions runs the Python test matrix, linting, package build checks, and docs deployment. A release workflow publishes to PyPI using Trusted Publishing once a PyPI publisher has been configured.

## Important limitations

- PII detection is heuristic and sample-based; it is not a DLP or compliance control.
- Leakage scoring is a single-feature screen, not causal analysis or cross-validated model evaluation.
- Inferred contracts are starting points, not automatically approved business policy.
- Generated cleaning operations may drop data or change types; inspect and test them before production use.
- Without DuckDB, Parquet and regular JSON fallback paths may materialize data in memory. CSV and JSON Lines support chunked fallback sampling.

See the [documentation website](https://priyanshusingh2003.github.io/schemaguard/) for detailed limitations and examples.

## Contributing

Bug reports, documentation fixes, tests, and carefully scoped feature proposals are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request. Do not commit real customer datasets, credentials, or personally identifiable information.

## License

SchemaGuard is distributed under the [MIT License](LICENSE).
