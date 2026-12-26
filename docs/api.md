# Python API reference

The examples below describe the public API exported from `schemaguard_engine`.

## Top-level functions

| Function | Signature | Returns |
|---|---|---|
| `analyze` | `analyze(source, target=None, n=5000, random_state=42)` | `ProfileReport` |
| `clean` | `clean(source, target=None, engine="pandas", output="cleaned.parquet", validate=True)` | `GeneratedCode` |
| `check` | `check(source, contract)` | `CheckResult` |
| `compare` | `compare(reference, current)` | `DriftReport` |
| `sample_source` | `sample_source(source, n=5000, random_state=42)` | `(DataFrame, true_row_count)` |

## Report and artifact objects

### `ProfileReport`

- `overview`: source and sample overview statistics.
- `columns`: per-column profile results.
- `warnings`: human-readable PII, leakage, and quality warnings.
- `to_dict()`: serializable mapping.
- `to_json()`: JSON representation.
- `contract()`: derive a `DataContract` from the profile.

### `GeneratedCode`

- `code`: complete standalone Python script.
- `save(path)`: write the generated script to disk.
- `validation`: parity-validation status and details, when validation is enabled.

### `DataContract`

- `save(path)`: write a JSON contract.
- `DataContract.load(path)`: read a contract from JSON.
- `export_ci_script(path)`: generate a self-contained contract-check script.

### `CheckResult`

- `ok`: `True` when no contract violation is found.
- `failures`: detailed failure messages.

### `DriftReport`

- `to_dict()`: serialize schema and distribution drift results.
- Per-column PSI summaries use the default stable/moderate/major bands described in the drift guide.

For exact fields and behavior, inspect the corresponding versioned source modules and tests. The API is in alpha and may evolve before 1.0.
