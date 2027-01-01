# Schema and population drift

<p class="sg-eyebrow">04 / MONITOR · DETECT</p>

<div class="sg-pill"><span class="sg-pill__dot"></span> Baseline comparison · PSI screening · Schema changes</div>

`compare(reference, current)` returns a `DriftReport` with schema changes, type changes, null-rate changes, and PSI summaries.

<h2 class="sg-step-heading"><span class="sg-step-badge">01</span> Compare a new batch with a baseline</h2>

```python
from schemaguard_engine import compare

report = compare("reference.csv", "current.csv")
print(report.to_dict())
```

<h2 class="sg-step-heading"><span class="sg-step-badge">02</span> Interpret PSI carefully</h2>

| PSI | Default interpretation |
|---:|---|
| `< 0.10` | Stable |
| `0.10–0.25` | Moderate drift |
| `>= 0.25` | Major drift |

Identifier-like columns are excluded from PSI because nearly every value may be unique. For an all-null numeric batch, nulls are treated as a distinct category so the distribution shift remains visible alongside the null-rate warning.

<div class="sg-guide-callout sg-guide-callout--caution">
  <p class="sg-guide-callout__label">PSI is a screening signal</p>
  <p>PSI depends on binning, population size, and data distribution. It is not a universal alert threshold. Calibrate bins and alert levels to the column's business meaning and expected seasonality.</p>
</div>

<h2 class="sg-step-heading"><span class="sg-step-badge">03</span> Review the changes detected</h2>

- Added or removed columns
- Inferred type changes
- Increases in null percentages
- Numeric and categorical distribution changes where comparable values can be profiled

<h2 class="sg-step-heading"><span class="sg-step-badge">04</span> Keep the reference stable</h2>

Run drift comparisons on stable baselines and record the baseline date and data window. A changing reference population can hide slow-moving drift.

## Related guides

- [Profile a dataset](profiling.md) to understand the signals used during inference.
- [Generate cleaning code](cleaning.md) to create reviewable transformations.
- [Create a data contract](contracts.md) to gate incoming batches.
