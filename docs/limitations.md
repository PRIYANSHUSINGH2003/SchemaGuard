# Limitations and safe use

SchemaGuard is an early-stage reliability aid. It is not a security boundary, compliance certification, or automatic approval system for data changes.

## Heuristic detection

PII detection uses patterns and checksums on sampled values. It can miss sensitive values and can flag non-sensitive values. Never rely on it as the only DLP control, and do not upload regulated data to a service merely to profile it.

Target leakage detection uses single-feature predictive strength. Correlation, post-event fields, and direct leakage can look similar. Validate suspicious columns with domain knowledge, temporal splits, and model evaluation.

Semantic types and IDs are inferred. A numeric identifier may look like a measurement, while a low-cardinality integer may be an enum.

## Sample-based statistics

Column statistics, PII observations, categorical values, quantiles, and leakage scores are sample-based. Rare values can be missed. The true row count may be exact on supported file-reader paths, but this does not make sample statistics exhaustive.

## Generated transformations

Generated cleaning code can drop columns or rows and can change data types. Review each operation, test on a copy, and compare output values with business rules before production use. Sample parity is not proof of full-data or semantic correctness.

## Contract inference

A contract derived from a sample encodes observed behavior, not necessarily intended business policy. Have an owner approve thresholds, categories, bounds, and requiredness before enforcing it as a CI gate.

## File and engine behavior

Performance and memory behavior depend on input format and optional engines. The pandas fallback may materialize Parquet and standard JSON documents. Install DuckDB for supported file scans and install the corresponding Parquet engine when needed.
