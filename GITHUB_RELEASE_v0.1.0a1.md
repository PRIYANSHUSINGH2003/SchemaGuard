# SchemaGuard Engine 0.1.0a1 — Initial Alpha Release

SchemaGuard is a data reliability and CI contract engine for Python data pipelines. It profiles tabular datasets, surfaces data-quality and privacy signals, generates reviewable cleaning scripts, creates JSON data contracts, validates incoming batches, and compares schema and population drift.

**This is an early alpha preview.** APIs, inferred recommendations, and generated cleaning operations may change. Review generated artifacts and validate behavior against representative data before using them in production.

## What is included

- **Deterministic sampling** for CSV, Parquet, JSON, and in-memory Pandas DataFrames, with an optional DuckDB acceleration path and Pandas fallbacks.
- **Dataset profiling** for semantic type hints, missingness, cardinality, skew, IQR outliers, duplicate share, numeric text, heuristic PII signals, and target-leakage screening signals.
- **Cleaning planning** that produces ordered, engine-neutral steps with risk, confidence, and rationale.
- **Standalone cleaning-code generation** for Pandas and Polars, with sample-level output validation. Generated scripts do not require SchemaGuard at runtime, but they do require the selected dataframe engine.
- **JSON data contracts** for schema and data expectations, plus batch validation suitable for CI gates.
- **Schema and population drift checks**, including added/removed columns, type changes, null-rate changes, and PSI-based distribution comparisons.
- **Optional command-line interface** with `analyze`, `clean`, `contract`, `check`, `drift`, and `sample` commands.

## Reliability and privacy hardening

This alpha also includes the current main-branch hardening work:

- Rejects unsupported object-valued fill literals and arbitrary Python objects before unsafe stringification or source generation.
- Validates generated cleaning output at sample cell-value level, not only by row and column shape.
- Aligns Pandas, DuckDB, and exported-script contract type-family and text-parseability checks.
- Uses a collision-free missing-value bucket for categorical PSI calculations.
- Avoids embedding detected PII samples in imputation scripts and categorical contract allow-lists, and excludes detected PII columns from inferred per-column operations and selected sample-derived contract bounds where detection succeeds.
- Checks integer contracts for numeric-text integrality and calculates percentile-tail violation rates over parseable non-null values consistently across validation backends.
- Runs generated-script validation in a timeout-bounded child process.
- Handles standard-library datetime literals in generated Polars fills.
- Rejects unsupported future contract versions and non-finite/non-JSON metadata.
- Includes custom theme overrides in source distributions and triggers documentation deployment when those overrides change.

## Install

Core Python API:

```bash
python -m pip install schemaguard-engine
```

Optional DuckDB, Polars, and PyArrow integrations:

```bash
python -m pip install "schemaguard-engine[fast]"
```

Optional command-line interface:

```bash
python -m pip install "schemaguard-engine[cli]"
```

Full optional workflow:

```bash
python -m pip install "schemaguard-engine[fast,cli]"
```

Python requirement: **Python 3.10 or later**.

## Quick example

```python
from schemaguard_engine import analyze, check, clean
from schemaguard_engine.contract import DataContract

report = analyze("events.csv", target="churn", n=5_000, random_state=42)
print(report.to_json())
print(report.warnings)

cleaning = clean("events.csv", target="churn", engine="pandas", validate=True)
cleaning.save("clean_events.py")

contract = report.contract()
contract.save("schema.json")

result = check("next_batch.csv", DataContract.load("schema.json"))
if not result.ok:
    raise SystemExit("Contract failed: " + "; ".join(result.failures))
```

## Important limitations

- PII detection is heuristic and sample-based. It is not a DLP, privacy, or compliance control and can miss sensitive fields.
- Target-leakage scoring is a single-feature screening signal, not causal analysis or cross-validated model evaluation.
- Inferred contracts are proposals, not automatically approved business rules.
- Generated cleaning scripts are executable Python. Inspect and test them before running them, especially with untrusted input.
- The validation child process is timeout-bounded process isolation, **not an operating-system security sandbox**.
- Sample-level validation does not prove full-file correctness or business-rule correctness.
- Without DuckDB, Parquet and regular JSON fallback paths may materialize data in memory. CSV and JSON Lines have chunked Pandas fallback sampling.
- No performance benchmark numbers are published in this release.

## Documentation and project links

- [Documentation](https://priyanshusingh2003.github.io/SchemaGuard/)
- [Source repository](https://github.com/PRIYANSHUSINGH2003/SchemaGuard)
- [Issue tracker](https://github.com/PRIYANSHUSINGH2003/SchemaGuard/issues)
- [Changelog](https://github.com/PRIYANSHUSINGH2003/SchemaGuard/blob/main/CHANGELOG.md)
- [PyPI project](https://pypi.org/project/schemaguard-engine/)

## Package naming

The distribution is published as **`schemaguard-engine`** and imported as **`schemaguard_engine`**. The separate PyPI distribution named `schemaguard` belongs to another project; install this package using the exact distribution name shown above.

## License

MIT License. See [LICENSE](https://github.com/PRIYANSHUSINGH2003/SchemaGuard/blob/main/LICENSE).
