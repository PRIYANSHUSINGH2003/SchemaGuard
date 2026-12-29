# Cleaning plans and generated code

<p class="sg-eyebrow">02 / REMEDIATE · GENERATE</p>

<div class="sg-pill"><span class="sg-pill__dot"></span> Reviewable plans · Pandas / Polars · Sample validation</div>

`clean()` creates a plan from the profile and generates a standalone script for Pandas or Polars.

<h2 class="sg-step-heading"><span class="sg-step-badge">01</span> Generate a cleaning script</h2>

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

<h2 class="sg-step-heading"><span class="sg-step-badge">02</span> Review the proposed plan</h2>

The engine can propose the following ordered operations:

- `drop_ids` — remove columns inferred to be identifiers when appropriate.
- `drop_high_missing` — remove columns above the configured missingness threshold.
- `drop_leakage` — remove columns flagged by the target leakage screen.
- `cast_numeric_text` — convert text columns that appear to contain numeric values.
- `normalize_text` — normalize whitespace in eligible text columns.
- `drop_duplicates` — remove duplicate rows.
- `fill_nulls` — fill remaining nulls using the selected strategy.

Every step includes a risk level, confidence score, and reason. The plan is a review artifact, not permission to delete or mutate production data.

<div class="sg-guide-callout sg-guide-callout--caution">
  <p class="sg-guide-callout__label">Human review required</p>
  <p>Inspect the ordered operations, risk, confidence, and rationale before running a generated script against business data. Keep the original source immutable and test against a controlled copy first.</p>
</div>

<h2 class="sg-step-heading"><span class="sg-step-badge">03</span> Understand validation scope</h2>

With `validate=True`, generated code is executed in an isolated namespace against the sample and compared with a Pandas reference result for row/column shape parity. This does not prove value-level equivalence for every possible dataset, full-file correctness, or semantic correctness. Test the generated script on a controlled copy before scheduling it.

<h2 class="sg-step-heading"><span class="sg-step-badge">04</span> Choose an execution engine</h2>

| Engine | Execution model | Use when |
|---|---|---|
| Pandas | Eager DataFrame operations | Small to medium datasets and broad ecosystem support |
| Polars | Lazy scan and streaming sink where supported | Larger file workloads and Polars-based pipelines |

## Related guides

- [Profile a dataset](profiling.md) to inspect signals before proposing changes.
- [Create a JSON contract](contracts.md) to enforce reviewed expectations.
- [Detect schema and population drift](drift.md) to compare incoming batches.
