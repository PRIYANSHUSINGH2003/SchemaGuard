# Getting started

## Requirements

- Python 3.10 or newer
- Pandas 2.0 or newer
- Optional: DuckDB, Polars, and PyArrow for faster file scanning and additional formats
- Optional: Typer and Rich for the command-line interface

## Install

```bash
# Core Python API
python -m pip install schemaguard-engine

# Fast file scans and Polars code generation
python -m pip install "schemaguard-engine[fast]"

# Terminal interface
python -m pip install "schemaguard-engine[cli]"

# All developer and documentation tools
python -m pip install "schemaguard-engine[dev,fast,cli,docs]"
```

## Profile your first dataset

```python
from schemaguard_engine import analyze

report = analyze("orders.csv", n=5_000, random_state=42)
print(report.overview)
print(report.warnings)
print(report.to_json())
```

The report separates source-level overview information from sampled column statistics. Check the `sampled_rows` field and any warnings before making policy decisions from the profile.

## Create a cleaning script

```python
from schemaguard_engine import clean

artifact = clean(
    "orders.csv",
    engine="pandas",  # or "polars" when installed
    output="orders_clean.parquet",
    validate=True,
)
artifact.save("clean_orders.py")
print(artifact.validation)
```

Generated code is intentionally reviewable. Inspect the plan, comments, source path, output path, and any destructive operations before running it against production data.

## Enforce a contract

```python
from schemaguard_engine import analyze, check
from schemaguard_engine.contract import DataContract

observed = analyze("reference.csv")
contract = observed.contract()
contract.save("schema.json")

loaded = DataContract.load("schema.json")
result = check("daily_batch.csv", loaded)
if not result.ok:
    raise SystemExit("Contract failed: " + "; ".join(result.failures))
```

## Use the CLI

```bash
schemaguard-engine analyze orders.csv
schemaguard-engine clean orders.csv --engine pandas -o clean_orders.py
schemaguard-engine contract orders.csv -o schema.json
schemaguard-engine check daily_batch.csv --contract schema.json
schemaguard-engine drift baseline.csv current.csv
```

The `check` command returns exit code `1` when validation fails, making it suitable for a CI job. Run `schemaguard-engine --help` or `schemaguard-engine <command> --help` for the installed command's options.
