# Changelog

All notable changes to SchemaGuard are recorded here.


## 0.1.0a2 — Reliability and responsive UI

- Fix numeric/date PII false positives, spurious leakage flags, and multiclass text-target scoring.
- Align datetime-contract validation and CSV null handling across dataframe and file readers.
- Support JSON-array inputs in generated Polars cleaners and normalize nested JSON values for profiling.
- Improve CLI errors, dependency-light cleaner defaults, generated-script path privacy, and drift diagnostics.
- Improve mobile documentation layout, desktop spacing, and workflow-card copy.

## 0.1.0a1 — Initial alpha

- Deterministic sampling with optional DuckDB acceleration.
- Data profiling with semantic type hints, messy numeric text, heuristic PII signals, and target leakage screening.
- Engine-neutral cleaning plan generation.
- Standalone Pandas and Polars cleaning script generation with sample parity validation.
- JSON data contracts and batch checks.
- Schema and population drift comparison using PSI.
- Typer + Rich command-line interface.
- GitHub Actions test, documentation, and Trusted Publishing workflows.
- Reject unsupported object-valued fill literals instead of interpolating arbitrary object representations into generated Python.
- Validate generated cleaning results at sample cell-value level, not only by shape.
- Align Pandas, DuckDB, and exported-script contract type-family and text parseability checks.
- Use a collision-free missing-value bucket for categorical PSI calculations.
- Avoid embedding detected PII samples in imputation scripts and categorical contract allow-lists.
- Keep detected PII columns out of inferred per-column transformations and numeric contract bounds.
- Reject arbitrary Python objects and ambiguous DataFrame schemas before profiling.
- Validate numeric-text integer contracts for integrality across Pandas, DuckDB and exported scripts.
- Calculate numeric percentile-tail violation rates over parseable non-null values consistently across validation backends.
- Execute generated-script validation in a timeout-bounded child process rather than the caller interpreter.
- Generate standalone Polars datetime fills using standard-library datetime literals.
- Reject unsupported future contract versions and non-finite/non-JSON metadata.
- Trigger documentation deployment when custom theme overrides change and include overrides in source distributions.

## 0.1.0a2 — Reliability and responsive UI

- Fix profiling, contract, sampling, cleaning-code, CLI, and drift edge cases.
- Improve mobile documentation layout and document CSV null semantics.
- Widen desktop content alignment to reduce excess left-side whitespace.

## 0.1.0 — Initial alpha

- Deterministic sampling with optional DuckDB acceleration.
- Data profiling with semantic type hints, messy numeric text, heuristic PII signals, and target leakage screening.
- Engine-neutral cleaning plan generation.
- Standalone Pandas and Polars cleaning script generation with sample parity validation.
- JSON data contracts and batch checks.
- Schema and population drift comparison using PSI.
- Typer + Rich command-line interface.
- GitHub Actions test, documentation, and Trusted Publishing workflows.
