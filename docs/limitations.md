---
title: Limitations and safe use

description: Understand the sampling, heuristic PII and leakage detection, inferred data contracts, generated transformations, and file-reader limitations in SchemaGuard.
tags:
  - Limitations
  - Safe use
  - PII
  - Sampling
  - Alpha
---

# Limitations and safe use

SchemaGuard is an early-stage data-reliability aid. It is not a security boundary, compliance certification, DLP control, or automatic approval system for data changes.

## Heuristic detection

PII detection uses patterns and checksums on sampled values. It can miss sensitive values and flag non-sensitive values. Never rely on it as the only DLP control, and do not upload regulated data to an external service merely to profile it.

Target leakage detection uses single-feature predictive strength. Correlation, post-event fields, and direct leakage can look similar. Validate suspicious columns with domain knowledge, temporal splits, and model evaluation.

Semantic types and IDs are inferred. A numeric identifier may look like a measurement, while a low-cardinality integer may be an enum.

## Sample-based statistics

Column statistics, PII observations, categorical values, quantiles, and leakage scores are sample-based. Rare values can be missed. An exact source row count on a supported reader path does not make sample statistics exhaustive.

## Generated transformations

Generated cleaning code can drop columns or rows and can change data types. Review every operation, test on a copy, and compare output values with business rules before production use. Sample-level shape parity is not proof of full-data or semantic correctness.

Generated scripts do not require SchemaGuard at runtime, but they do require their selected dataframe engine and appropriate file readers.

## Contract inference

A contract derived from a sample encodes observed behavior, not necessarily intended business policy. Have an owner approve thresholds, categories, bounds, requiredness, and ID treatment before enforcing it as a CI gate.

## File and engine behavior

Performance and memory behavior depend on input format and optional engines. With DuckDB installed, supported file paths can use DuckDB scans. Without DuckDB, the pandas fallback streams CSV and JSON Lines, while Parquet and regular JSON may be materialized in memory.

## Benchmarks and production readiness

No benchmark results are published yet. Do not infer throughput or memory guarantees from the presence of optional engines. Validate SchemaGuard on representative data, with recorded dependency versions and measured workloads, before adopting it in a production pipeline.
