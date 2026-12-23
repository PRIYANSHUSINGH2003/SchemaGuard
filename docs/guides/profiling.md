# Profiling data

`analyze(source, target=None, n=5000, random_state=42)` samples the source and produces a `ProfileReport`.

```python
from schemaguard_engine import analyze

report = analyze("customers.parquet", target="renewed", n=10_000)
summary = report.to_dict()
print(summary["overview"])
print(report.columns["email"])
for warning in report.warnings:
    print(warning)
```

## What the profiler reports

| Signal | Meaning | Interpretation |
|---|---|---|
| Overview | Source row count, column count, memory estimate, duplicate share | Distinguish source totals from sampled estimates |
| Semantic type | Integer, float, boolean, datetime, categorical, free text, or ID | Heuristic classification, not a type contract |
| Missingness | Null count and percentage | Review sample size and business tolerance |
| Cardinality | Distinct values in the sample | Useful for spotting IDs and near-unique fields |
| Skewness | Distribution asymmetry for numeric columns | Large values can indicate long tails |
| IQR outliers | Share outside the 1.5×IQR fences | A screening statistic, not proof of invalid data |
| Messy numbers | Text values parseable after currency, commas, and percent cleanup | Review locale-specific number formats |
| PII | Email, phone, IP, and Luhn-valid card-number patterns | Heuristic warning only; inspect false positives and false negatives |
| Leakage | Single-column predictive score against the supplied target | A high score can be suspicious but is not proof of leakage |

## Sampling and reproducibility

Use a fixed `random_state` to make sampling repeatable for the same input and reader path. With DuckDB installed, supported file sources use DuckDB scans. The pandas fallback streams CSV and JSON Lines; Parquet and regular JSON may require full materialization in the fallback path.

The profiler is sample-oriented. Rare PII, categories, and target relationships may be missed. A profile is not a substitute for complete-data validation where exhaustive checks are required.
