---
title: Dataset profiling and ProfileReport
description: Learn how SchemaGuard analyze() profiles tabular data, samples rows deterministically, infers semantic types, and reports missingness, cardinality, PII, and leakage signals.
tags:
  - Profiling
  - analyze
  - ProfileReport
  - random_state
  - PII
  - numeric_text
  - Data quality
---

# Profiling data

`analyze(source, target=None, n=5000, random_state=42)` samples a source and returns a `ProfileReport`.

```python
from schemaguard_engine import analyze

report = analyze(
    "customers.parquet",
    target="renewed",
    n=10_000,
    random_state=42,
)

summary = report.to_dict()
print(summary["overview"])
print(report.columns["email"])
print(report.warnings)
```

Use `random_state` to make sampling repeatable for the same input and reader path. The optional `target` column enables single-feature predictive-strength screening; it does not prove that a feature leaks information.

## What the profiler reports

| Signal | Meaning | How to interpret it |
|---|---|---|
| Overview | Source row count, column count, memory estimate, and duplicate share | Distinguish source-level counts from sample-level statistics. |
| Semantic type | Integer, float, boolean, datetime, categorical, free text, or ID | A heuristic classification, not a business-approved schema. |
| Missingness | Null count and percentage | Compare with business tolerance and the sample size. |
| Cardinality | Distinct values in the sample | Useful for finding identifiers and near-unique columns. |
| Skewness | Numeric distribution asymmetry | A long tail can be valid or can deserve investigation. |
| IQR outliers | Values outside the 1.5×IQR fences | A screening statistic, not proof that a value is invalid. |
| `numeric_text` | Text values that parse as numbers after supported cleanup | Check locale-specific separators and currency formats. |
| PII | Email, phone, IP, and Luhn-valid card-number patterns | Heuristic and sample-based; false positives and false negatives are possible. |
| Leakage | Single-column predictive strength against the supplied target | A high score is a review signal, not proof of target leakage. |

## Reproducible sampling and source paths

For supported file inputs, SchemaGuard can use DuckDB when it is installed. Without DuckDB, the pandas fallback streams CSV and JSON Lines. Parquet and regular JSON may require full materialization in the fallback path. In-memory DataFrames can also be profiled.

The source format and optional reader affect the execution path. Record dependency versions and sampling parameters when comparing profiles across environments.

## Read the report carefully

- `report.overview` contains source and sample overview statistics.
- `report.columns` contains per-column information, including `semantic_type`, `null_percentage`, and `cardinality`.
- `report.warnings` contains human-readable signals.
- `report.to_dict()` and `report.to_json()` provide serializable representations.
- `report.contract()` creates a starting `DataContract` from the observations.

## Limitations

Profiling is sample-oriented. Rare PII, categories, and target relationships may be missed. The profiler is not a substitute for complete-data validation, a DLP control, or domain review. See [limitations and safe use](../limitations.md).
