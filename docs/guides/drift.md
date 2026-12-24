---
title: Schema and population drift detection with PSI
description: Compare reference and current datasets with SchemaGuard compare(), inspect added or removed columns, type changes, null-rate shifts, and Population Stability Index (PSI).
tags:
  - Drift
  - compare
  - DriftReport
  - PSI
  - Schema changes
  - Population stability
---

# Schema and population drift

`compare(reference, current)` returns a `DriftReport` containing schema changes, type changes, null-rate changes, and population stability summaries.

```python
from schemaguard_engine import compare

report = compare("baseline.csv", "current.csv")
print(report.to_dict())
```

## Changes reported

- Added columns and removed columns.
- Inferred type changes.
- Increases in null percentages.
- Numeric and categorical distribution changes where comparable values can be profiled.

## PSI interpretation

Population Stability Index (PSI) is a screening measure used to compare distributions.

| PSI | Default interpretation |
|---:|---|
| `< 0.10` | Stable |
| `0.10–0.25` | Moderate drift |
| `>= 0.25` | Major drift |

PSI depends on binning, population size, data distribution, and the compared time windows. These default bands are not universal alert thresholds. Calibrate them to column meaning, sample sizes, and expected seasonality.

## CLI comparison

Use the baseline first and the current dataset second:

```bash
sguard drift baseline.csv current.csv
```

The command reports added and removed columns and prints PSI values and status for comparable columns.

## Choose a stable reference

Run comparisons against a known and versioned baseline. Record the baseline date and data window. A baseline that changes continuously can hide slow-moving drift. Investigate meaningful signals with domain owners before treating them as incidents.
