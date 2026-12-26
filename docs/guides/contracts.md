# Data contracts

A `DataContract` stores a reviewable snapshot of schema and statistical expectations.

```python
from schemaguard_engine import analyze, check
from schemaguard_engine.contract import DataContract

contract = analyze("trusted_reference.parquet").contract()
contract.save("contracts/orders-v1.json")

contract = DataContract.load("contracts/orders-v1.json")
result = check("incoming/orders-2026-12-23.csv", contract)
print(result.ok)
for failure in result.failures:
    print(failure)
```

## What is captured

Contracts include expected column names and inferred types, allowed null-rate thresholds with tolerance, numeric percentile bounds, non-negative constraints, and observed categorical values when the profile can enumerate them.

Treat an inferred contract as a starting point. Review the observed categories, quantiles, non-negative constraints, null-rate tolerance, and ID columns with the data owner before committing it.

## CI check

Generate a portable check script:

```python
contract.export_ci_script("scripts/check_orders_contract.py")
```

Run it from a workflow after installing the data engine and file readers required by the source format. The generated script exits non-zero on contract violations. DuckDB-backed validation is used when DuckDB is available; the fallback path may materialize data in memory.

## Version your contracts

Commit contract JSON files alongside pipeline code. Prefer a new versioned contract file for intentional breaking changes rather than silently replacing a baseline. Review the diff in a pull request and record why the contract changed.


## Contract file validation and sensitive categories

`DataContract.load()` validates the JSON structure, currently supported contract version (`1`), dtype-family names, thresholds, numeric bounds, and allowed-value scalar types before returning a contract. Columns flagged as potentially containing PII do not receive sample-derived category allow-lists or numeric bounds. Numeric-text integer rules also reject fractional values even when they parse successfully. These are conservative consistency and artifact-minimization measures, not a guarantee that a contract contains no sensitive information. Review contract files before committing them.

Numeric percentile-tail violation rates are evaluated over non-null parseable numeric values, matching the denominator used when the contract is inferred. Null-rate limits are checked separately.
