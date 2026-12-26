# Schema and population drift

`compare(reference, current)` returns a `DriftReport` with schema changes, type changes, null-rate changes, and PSI summaries.

```python
from schemaguard_engine import compare

report = compare("reference.csv", "current.csv")
print(report.to_dict())
```

## PSI interpretation

| PSI | Default interpretation |
|---:|---|
| `< 0.10` | Stable |
| `0.10–0.25` | Moderate drift |
| `>= 0.25` | Major drift |

PSI depends on binning, population size, and data distribution. It is a screening measure, not a universal alert threshold. Calibrate bins and alert levels to the column's business meaning and expected seasonality.

## Changes detected

- Added or removed columns
- Inferred type changes
- Increases in null percentages
- Numeric and categorical distribution changes where comparable values can be profiled

Run drift comparisons on stable baselines and record the baseline date and data window. A changing reference population can hide slow-moving drift.
