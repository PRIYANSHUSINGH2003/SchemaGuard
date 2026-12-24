---
title: JSON data contracts and CI validation
description: Create, serialize, version, and enforce SchemaGuard DataContract JSON expectations with check(), rows_checked, and CI-friendly non-zero exit codes.
tags:
  - Data contracts
  - DataContract
  - check
  - JSON schema
  - CI
  - rows_checked
---

# Data contracts

A `DataContract` stores a reviewable snapshot of schema and statistical expectations inferred from a `ProfileReport`.

## Create and save a contract

```python
from schemaguard_engine import analyze

report = analyze("trusted_reference.parquet", random_state=42)
contract = report.contract()
contract.save("contracts/orders-v1.json")
```

The contract can include expected column names and inferred types, allowed null-rate thresholds with tolerance, numeric percentile bounds, non-negative constraints, and observed categorical values when the profile can enumerate them.

## Load and check an incoming batch

```python
from schemaguard_engine import check
from schemaguard_engine.contract import DataContract

expected = DataContract.load("contracts/orders-v1.json")
result = check("incoming/orders.csv", expected)

print(result.ok)
print(result.rows_checked)

for failure in result.failures:
    print(failure)
```

`CheckResult.ok` is true when no contract violations are found. `CheckResult.failures` contains the reported issues, and `rows_checked` records the number of rows checked by the validation path.

## CI check

Use the CLI's non-zero exit behavior to gate a pipeline step:

```bash
sguard check incoming/orders.csv --contract contracts/orders-v1.json
```

The `check` command exits with status `1` on contract violations. The CLI is available as `sguard` or `schemaguard-engine` after installing the `cli` extra.

You can also export a portable check script:

```python
contract.export_ci_script("scripts/check_orders_contract.py")
```

Run the script in an environment with the data engine and file readers required by the source format. DuckDB-backed validation is used when DuckDB is available; the fallback path may materialize data in memory.

## Version your contracts

Commit contract JSON files alongside pipeline code. Prefer a new versioned contract file for intentional breaking changes rather than silently replacing a baseline. Review contract diffs in a pull request and record why thresholds, categories, bounds, or required columns changed.

## Contract inference is not policy approval

A profile records observed sample behavior. It does not know which columns are required by the business, whether a category is deprecated, or which null rate is acceptable. Have a data owner review the inferred contract before enforcing it.
