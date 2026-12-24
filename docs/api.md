---
title: SchemaGuard Python API reference
description: Reference for schemaguard_engine analyze, clean, check, compare, sample_source, ProfileReport, GeneratedCode, DataContract, CheckResult, and DriftReport.
tags:
  - API
  - schemaguard_engine
  - analyze
  - clean
  - check
  - compare
  - ProfileReport
  - GeneratedCode
  - DataContract
  - DriftReport
---

# Python API reference

The public API is exported from `schemaguard_engine`. The package distribution is named `schemaguard-engine`.

## Top-level functions

| Function | Signature | Returns |
|---|---|---|
| `analyze` | `analyze(source, target=None, n=5000, random_state=42)` | `ProfileReport` |
| `clean` | `clean(source, target=None, engine="pandas", output="cleaned.parquet", validate=True)` | `GeneratedCode` |
| `check` | `check(source, contract)` | `CheckResult` |
| `compare` | `compare(reference, current)` | `DriftReport` |
| `sample_source` | `sample_source(source, n=5000, random_state=42)` | `(DataFrame, true_row_count)` |

## ProfileReport

Returned by `analyze()`.

- `overview`: source and sample overview statistics.
- `columns`: per-column profile results, including inferred semantic types and quality signals.
- `warnings`: human-readable PII, leakage, and data-quality warnings.
- `sample`: sampled Pandas DataFrame used for profile-derived operations.
- `to_dict()`: serializable mapping.
- `to_json()`: JSON representation.
- `contract()`: derive a `DataContract` from the profile.

## GeneratedCode

Returned by `clean()`.

- `code`: complete standalone Python script.
- `engine`: selected engine (`pandas` or `polars`).
- `plan`: ordered `PlanStep` objects with operation, columns, risk, confidence, reason, and parameters.
- `save(path)`: write the generated script to disk.
- `validation`: sample-level parity-validation status and details when validation is enabled.

## DataContract

`DataContract` is a JSON-serializable set of expected schema and statistical rules.

- `DataContract.from_report(report)`: derive a contract from a profile report.
- `save(path)`: write contract JSON to disk.
- `DataContract.load(path)`: load a saved contract.
- `export_ci_script(path)`: write a portable contract-check script.

Typical usage:

```python
from schemaguard_engine import analyze, check
from schemaguard_engine.contract import DataContract

contract = analyze("reference.csv").contract()
contract.save("schema.json")
result = check("incoming.csv", DataContract.load("schema.json"))
```

## CheckResult

Returned by `check()`.

- `ok`: `True` when no contract violations are found.
- `failures`: list of failure messages.
- `rows_checked`: number of rows checked by the validation path.
- `messages`: alias for the failure list.
- `to_dict()`: JSON-friendly result mapping.

## DriftReport

Returned by `compare()`.

- `added_columns` and `removed_columns`: schema changes.
- `psi`: per-column Population Stability Index values.
- `psi_status`: default stable, moderate, or major status for PSI results.
- `warnings`: human-readable drift warnings.
- `to_dict()`: serializable report mapping.

The public API is early alpha and may evolve before 1.0. For exact behavior, use the source and tests for the installed release.
