---
title: Cleaning plans and Pandas or Polars code generation
description: Understand SchemaGuard clean(), risk-tagged cleaning plan steps, generated standalone Python scripts, validation scope, and Pandas or Polars engine selection.
tags:
  - Cleaning
  - clean
  - Pandas
  - Polars
  - Code generation
  - GeneratedCode
---

# Cleaning plans and generated code

`clean()` profiles a source, creates an ordered cleaning plan, and generates a standalone Python script for Pandas or Polars.

```python
from schemaguard_engine import clean

artifact = clean(
    "transactions.csv",
    target="chargeback",
    engine="polars",
    output="transactions_clean.parquet",
    validate=True,
)

artifact.save("clean_transactions.py")
print(artifact.validation)
```

The returned `GeneratedCode` includes the generated source, selected engine, plan steps, and validation metadata.

## Plan operations

The engine can propose these ordered operations based on profile evidence:

| Operation | Purpose | Review before applying |
|---|---|---|
| `drop_ids` | Remove identifier-like columns | Confirm the field is not needed for joins, auditing, or downstream logic. |
| `drop_high_missing` | Remove columns with at least 50% sampled missingness | Confirm missingness is not meaningful or expected. |
| `drop_leakage` | Flag columns with high single-feature target predictiveness | Investigate temporal meaning and data lineage before dropping. |
| `cast_numeric_text` | Convert text columns that appear numeric | Confirm currency, separators, and locale conventions. |
| `normalize_text` | Trim leading and trailing whitespace in eligible text columns | Confirm whitespace is not significant in the domain. |
| `drop_duplicates` | Remove duplicate rows found by the plan | Confirm the chosen row identity and deduplication semantics. |
| `fill_nulls` | Fill remaining nulls using sample-derived median or mode | Confirm imputation strategy and its effect on distributions. |

Every plan step includes a risk level, confidence score, reason, and parameters. A plan is a review artifact, not permission to mutate production data.

## Validation scope

With `validate=True`, generated code runs in an isolated namespace against the profile sample and compares the result with a Pandas reference for row and column shape parity. This is not a proof of value-level equivalence, full-file correctness, or business-rule correctness.

Generated scripts do not import SchemaGuard at runtime, but they still require the selected engine (`pandas` or `polars`) and an appropriate reader/writer for the file format. Test generated scripts on a controlled copy and inspect destructive steps before production use.

## Choose an engine

| Engine | Execution model | Typical use |
|---|---|---|
| Pandas | Eager DataFrame operations | Small to medium datasets and broad ecosystem compatibility. |
| Polars | Lazy transformations and streaming sink where supported | Workloads that already use Polars or need its lazy execution model. |

Polars support is optional. Install the `fast` extra to add Polars, DuckDB, and PyArrow integrations:

```bash
python -m pip install "schemaguard-engine[fast]"
```

## CLI

The CLI supports `schemaguard-engine clean` and its shorter alias `sguard clean`:

```bash
sguard clean transactions.csv --engine polars -o clean_transactions.py
```

Use `--no-validate` to skip sample-level parity validation. Run `sguard clean --help` for the current options.
