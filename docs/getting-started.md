---
title: Get started with SchemaGuard
description: Install schemaguard-engine, profile a CSV or Parquet dataset, generate cleaning code, and create your first JSON data contract.
tags:
  - Installation
  - Quickstart
  - schemaguard-engine
  - Python
  - CLI
---

# Get started

SchemaGuard is a Python data-reliability toolkit for profiling tabular datasets, producing reviewable cleaning scripts, creating JSON data contracts, and comparing datasets for drift.

## Requirements

- Python 3.10 or newer.
- Pandas 2.0 or newer (installed with the core package).
- Optional DuckDB for supported fast file scans.
- Optional Polars and PyArrow for Polars code generation and additional file support.
- Optional Typer and Rich for the command-line interface.

## Install

Install the core Python API:

```bash
python -m pip install schemaguard-engine
```

Install the optional fast readers and Polars integration:

```bash
python -m pip install "schemaguard-engine[fast]"
```

Install the terminal interface:

```bash
python -m pip install "schemaguard-engine[cli]"
```

For local development, install the project from its repository with the development, fast, CLI, and documentation extras:

```bash
python -m pip install -e ".[dev,fast,cli,docs]"
```

## Profile your first dataset

```python
from schemaguard_engine import analyze

report = analyze("orders.csv", n=5_000, random_state=42)

print(report.overview)
print(report.warnings)
print(report.to_json())
```

`analyze()` returns a `ProfileReport`. The overview contains source and sample information; per-column statistics, semantic types, and heuristic signals are available through the report. Statistics derived from a sample are not exhaustive checks of every source row.

## Generate a cleaning script

```python
from schemaguard_engine import clean

artifact = clean(
    "orders.csv",
    engine="pandas",  # or "polars" when Polars is installed
    output="orders_clean.parquet",
    validate=True,
)
artifact.save("clean_orders.py")
print(artifact.validation)
```

The generated script is standalone with respect to SchemaGuard, but it still requires its selected dataframe engine and the appropriate file reader. Inspect the plan and test the script against a controlled copy before using it on important data.

## Create and check a data contract

```python
from schemaguard_engine import analyze, check
from schemaguard_engine.contract import DataContract

observed = analyze("reference.csv", random_state=42)
contract = observed.contract()
contract.save("schema.json")

expected = DataContract.load("schema.json")
result = check("daily_batch.csv", expected)

if not result.ok:
    raise SystemExit("Contract failed: " + "; ".join(result.failures))
```

An inferred contract is a starting point. Review column types, null-rate tolerances, bounds, and allowed categories with the data owner before enforcing it.

## Use the CLI

Install `schemaguard-engine[cli]` to use either the full command name or its shorter alias, `sguard`.

```bash
# Profile a dataset
sguard analyze orders.csv --sample 5000

# Generate a cleaning script
sguard clean orders.csv --engine pandas -o clean_orders.py

# Create and check a JSON contract
sguard contract orders.csv -o schema.json
sguard check daily_batch.csv --contract schema.json

# Compare a reference and a current dataset
sguard drift baseline.csv current.csv
```

The `check` command exits with status `1` when a contract check fails, making it suitable for a CI job. Use `sguard --help` or `schemaguard-engine --help` for the available command options.

## Next steps

- [Profile data](guides/profiling.md) and understand the meaning of each signal.
- [Review cleaning plans](guides/cleaning.md) before applying generated transformations.
- [Create data contracts](guides/contracts.md) and version the JSON with your pipeline.
- [Compare schema and population drift](guides/drift.md) across batches.
