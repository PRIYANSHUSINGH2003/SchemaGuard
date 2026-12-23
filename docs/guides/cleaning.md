# Cleaning plans and generated code

`clean()` creates a plan from the profile and generates a standalone script for Pandas or Polars.

```python
from schemaguard_engine import clean

script = clean(
    "transactions.csv",
    target="chargeback",
    engine="polars",
    output="transactions_clean.parquet",
    validate=True,
)
script.save("clean_transactions.py")
```

## Plan steps

The engine can propose the following ordered operations:

- `drop_ids` — remove columns inferred to be identifiers when appropriate.
- `drop_high_missing` — remove columns above the configured missingness threshold.
- `drop_leakage` — remove columns flagged by the target leakage screen.
- `cast_numeric_text` — convert text columns that appear to contain numeric values.
- `normalize_text` — normalize whitespace in eligible text columns.
- `drop_duplicates` — remove duplicate rows.
- `fill_nulls` — fill remaining nulls using the selected strategy.

Every step includes a risk level, confidence score, and reason. The plan is a review artifact, not permission to delete or mutate production data.

## Validation scope

With `validate=True`, generated code is executed in an isolated namespace against the sample and compared with a Pandas reference result for row/column shape parity. This does not prove value-level equivalence for every possible dataset, full-file correctness, or semantic correctness. Test the generated script on a controlled copy before scheduling it.

## Engine selection

| Engine | Execution model | Use when |
|---|---|---|
| Pandas | Eager DataFrame operations | Small to medium datasets and broad ecosystem support |
| Polars | Lazy scan and streaming sink where supported | Larger file workloads and Polars-based pipelines |
