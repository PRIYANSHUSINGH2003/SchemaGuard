"""Serializable data contracts and single-pass DuckDB validation."""

from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


@dataclass(slots=True)
class CheckResult:
    """Result of validating a dataset against a DataContract."""

    ok: bool
    failures: list[str] = field(default_factory=list)
    rows_checked: int = 0

    @property
    def messages(self) -> list[str]:
        return self.failures

    def to_dict(self) -> dict[str, Any]:
        return {"ok": self.ok, "rows_checked": self.rows_checked, "failures": list(self.failures)}


@dataclass(slots=True)
class DataContract:
    """JSON-serializable expectations inferred from a ProfileReport."""

    columns: dict[str, dict[str, Any]]
    version: int = 1
    source_rows: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_report(cls, report: Any) -> DataContract:
        sample = report.sample
        contract_columns: dict[str, dict[str, Any]] = {}
        for name, info in report.columns.items():
            series = sample[name]
            null_rate = float(info.get("null_percentage", 0.0)) / 100.0
            count = max(1, len(sample))
            # Two standard errors (with a 1-point floor) provide finite-sample tolerance.
            tolerance = 2.0 * math.sqrt(max(null_rate * (1.0 - null_rate), 0.0) / count)
            max_null_rate = min(1.0, null_rate + max(0.01, tolerance))
            if pd.api.types.is_datetime64_any_dtype(series.dtype):
                dtype_family = "datetime"
            elif pd.api.types.is_bool_dtype(series.dtype):
                dtype_family = "boolean"
            elif pd.api.types.is_numeric_dtype(series.dtype):
                dtype_family = "numeric"
            elif pd.api.types.is_object_dtype(series.dtype) or pd.api.types.is_string_dtype(series.dtype) or isinstance(series.dtype, pd.CategoricalDtype):
                dtype_family = "string"
            else:
                dtype_family = "other"
            spec: dict[str, Any] = {
                "type": info.get("semantic_type", "categorical"),
                "dtype_family": dtype_family,
                "numeric_text": bool(info.get("numeric_text", False)),
                "max_null_percentage": round(max_null_rate * 100.0, 4),
                "sample_null_percentage": round(null_rate * 100.0, 4),
            }
            semantic_type = info.get("semantic_type")
            # Do not persist sample-derived numeric bounds or values for a
            # column flagged as potentially sensitive (for example card/phone
            # identifiers that happen to be numeric-looking strings).
            if (semantic_type in {"integer", "float"} or info.get("numeric_text")) and not info.get("pii"):
                if info.get("numeric_text"):
                    numeric = pd.to_numeric(
                        series.astype("string")
                        .str.replace(r"[₹$€,%\s]", "", regex=True)
                        .str.replace(",", "", regex=False),
                        errors="coerce",
                    )
                else:
                    numeric = pd.to_numeric(series, errors="coerce")
                values = numeric.dropna()
                if not values.empty:
                    lower, upper = values.quantile([0.01, 0.99])
                    spec["numeric_bounds"] = [float(lower), float(upper)]
                    # Record the observed reference tail rates so this contract accepts
                    # its own training population while detecting an increased tail rate.
                    spec["numeric_lower_tail_percentage"] = float((values < lower).mean() * 100)
                    spec["numeric_upper_tail_percentage"] = float((values > upper).mean() * 100)
                    spec["non_negative"] = bool(float(values.min()) >= 0)
            elif semantic_type == "categorical" and not info.get("pii"):
                # Do not persist sample values from columns flagged as potentially
                # sensitive. PII detection is heuristic, so review contracts before
                # committing or sharing them.
                values = series.dropna().unique().tolist()
                if len(values) <= 500:
                    spec["allowed_values"] = [
                        value.item() if isinstance(value, np.generic) else value
                        for value in values
                    ]
            contract_columns[name] = spec
        return cls(
            columns=contract_columns,
            source_rows=int(report.overview.get("row_count", len(sample))),
            metadata={"generated_from_sample_rows": int(len(sample))},
        )

    def validate(self) -> None:
        """Validate a version-1 contract without coercing untrusted values."""
        if type(self.columns) is not dict:
            raise ValueError("contract columns must be a JSON object")
        if type(self.version) is not int:
            raise ValueError("contract version must be an integer")
        if self.version != 1:
            raise ValueError(f"unsupported contract version {self.version}; supported version is 1")
        if type(self.source_rows) is not int or self.source_rows < 0:
            raise ValueError("contract source_rows must be a non-negative integer")
        if type(self.metadata) is not dict:
            raise ValueError("contract metadata must be a JSON object")

        def validate_json_value(value: Any, location: str) -> None:
            value_type = type(value)
            if value is None or value_type in {str, int, bool}:
                return
            if value_type is float:
                if not math.isfinite(value):
                    raise ValueError(f"{location} cannot contain NaN or infinity")
                return
            if value_type is list:
                for index, item in enumerate(value):
                    validate_json_value(item, f"{location}[{index}]")
                return
            if value_type is dict:
                for key, item in value.items():
                    if type(key) is not str:
                        raise ValueError(f"{location} object keys must be strings")
                    validate_json_value(item, f"{location}.{key}")
                return
            raise ValueError(f"{location} must contain only finite JSON-compatible values")

        validate_json_value(self.metadata, "contract metadata")

        allowed_families = {"numeric", "string", "boolean", "datetime", "other"}
        allowed_semantics = {
            "id", "boolean", "datetime", "integer", "float", "categorical", "free_text"
        }
        allowed_spec_keys = {
            "type",
            "dtype_family",
            "numeric_text",
            "max_null_percentage",
            "sample_null_percentage",
            "numeric_lower_tail_percentage",
            "numeric_upper_tail_percentage",
            "numeric_bounds",
            "non_negative",
            "allowed_values",
        }
        for name, spec in self.columns.items():
            if type(name) is not str or not name:
                raise ValueError("contract column names must be non-empty strings")
            if type(spec) is not dict:
                raise ValueError(f"contract specification for {name!r} must be an object")
            if any(type(key) is not str for key in spec):
                raise ValueError(f"contract field names for {name!r} must be strings")
            unknown_keys = set(spec) - allowed_spec_keys
            if unknown_keys:
                raise ValueError(
                    f"unsupported contract fields for {name!r}: {', '.join(sorted(unknown_keys))}"
                )

            semantic = spec.get("type")
            if semantic is not None:
                if type(semantic) is not str:
                    raise ValueError(f"contract type for {name!r} must be a string")
                if semantic not in allowed_semantics:
                    raise ValueError(f"unsupported contract type for {name!r}: {semantic}")
            family = spec.get("dtype_family")
            if family is not None:
                if type(family) is not str:
                    raise ValueError(f"dtype_family for {name!r} must be a string")
                if family not in allowed_families:
                    raise ValueError(f"unsupported dtype_family for {name!r}: {family}")

            if "numeric_text" in spec and type(spec["numeric_text"]) is not bool:
                raise ValueError(f"numeric_text for {name!r} must be boolean")
            if spec.get("numeric_text") and semantic not in {None, "integer", "float"}:
                raise ValueError(f"numeric_text for {name!r} requires an integer or float semantic type")
            if "non_negative" in spec and type(spec["non_negative"]) is not bool:
                raise ValueError(f"non_negative for {name!r} must be boolean")

            for key in (
                "max_null_percentage",
                "sample_null_percentage",
                "numeric_lower_tail_percentage",
                "numeric_upper_tail_percentage",
            ):
                if key in spec:
                    value = spec[key]
                    if type(value) not in {int, float}:
                        raise ValueError(f"{key} for {name!r} must be numeric")
                    if not math.isfinite(value) or not 0.0 <= value <= 100.0:
                        raise ValueError(f"{key} for {name!r} must be between 0 and 100")

            if "numeric_bounds" in spec:
                bounds = spec["numeric_bounds"]
                if type(bounds) not in {list, tuple} or len(bounds) != 2:
                    raise ValueError(f"numeric_bounds for {name!r} must contain two numbers")
                if any(type(value) not in {int, float} or not math.isfinite(value) for value in bounds):
                    raise ValueError(f"numeric_bounds for {name!r} must contain finite numbers")
                if float(bounds[0]) > float(bounds[1]):
                    raise ValueError(f"numeric_bounds for {name!r} must be ordered low to high")
                if semantic not in {None, "integer", "float"} and not spec.get("numeric_text"):
                    raise ValueError(f"numeric_bounds for {name!r} require a numeric semantic type")

            if "non_negative" in spec and spec["non_negative"] and semantic not in {None, "integer", "float"}:
                raise ValueError(f"non_negative for {name!r} requires a numeric semantic type")

            if "allowed_values" in spec:
                allowed = spec["allowed_values"]
                if type(allowed) is not list:
                    raise ValueError(f"allowed_values for {name!r} must be a list")
                for value in allowed:
                    if value is not None and type(value) not in {str, int, float, bool}:
                        raise ValueError(f"allowed_values for {name!r} must contain JSON scalars")
                    if type(value) is float and not math.isfinite(value):
                        raise ValueError(f"allowed_values for {name!r} cannot contain NaN or infinity")

    def to_dict(self) -> dict[str, Any]:
        self.validate()
        return {
            "version": self.version,
            "source_rows": self.source_rows,
            "metadata": self.metadata,
            "columns": self.columns,
        }

    def save(self, path: str | os.PathLike[str]) -> Path:
        destination = Path(path).expanduser()
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(self.to_dict(), indent=2, default=_json_default), encoding="utf-8")
        return destination

    @classmethod
    def load(cls, path: str | os.PathLike[str]) -> DataContract:
        def reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
            result: dict[str, Any] = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError(f"duplicate JSON key in contract: {key!r}")
                result[key] = value
            return result

        def reject_nonstandard_constant(value: str) -> None:
            raise ValueError(f"non-standard JSON numeric constant is not allowed: {value}")

        payload = json.loads(
            Path(path).expanduser().read_text(encoding="utf-8"),
            object_pairs_hook=reject_duplicate_keys,
            parse_constant=reject_nonstandard_constant,
        )
        if not isinstance(payload, dict):
            raise ValueError("contract file must contain a JSON object")
        contract = cls(
            columns=payload.get("columns"),
            version=payload.get("version", 1),
            source_rows=payload.get("source_rows", 0),
            metadata=payload.get("metadata", {}),
        )
        contract.validate()
        return contract

    def export_ci_script(self, path: str | os.PathLike[str]) -> Path:
        """Write an independent Python CI script that exits 1 on violations."""
        contract_json = json.dumps(self.to_dict(), separators=(",", ":"), default=_json_default)
        script_template = r'''#!/usr/bin/env python3
"""Standalone SchemaGuard CI contract check. Requires pandas and a parquet engine for Parquet."""
import argparse
import json
from pathlib import Path
import sys
import pandas as pd

CONTRACT = json.loads(__CONTRACT_JSON__)


def read_frame(path):
    suffix = Path(path).suffix.lower()
    if suffix == ".csv": return pd.read_csv(path)
    if suffix == ".parquet": return pd.read_parquet(path)
    if suffix == ".json":
        try: return pd.read_json(path, lines=True)
        except ValueError: return pd.read_json(path)
    raise ValueError("Unsupported source type: " + suffix)


def type_matches(series, spec):
    expected = spec.get("type")
    family = spec.get("dtype_family")
    non_null = series.notna()
    denominator = int(non_null.sum())
    is_string = (pd.api.types.is_object_dtype(series.dtype) or
                 pd.api.types.is_string_dtype(series.dtype) or
                 isinstance(series.dtype, pd.CategoricalDtype))
    is_real_numeric = (pd.api.types.is_numeric_dtype(series.dtype) and
                       not pd.api.types.is_bool_dtype(series.dtype) and
                       not pd.api.types.is_complex_dtype(series.dtype))
    if spec.get("numeric_text"):
        parsed = pd.to_numeric(series.astype("string").str.replace(r"[₹$€,%\s]", "", regex=True).str.replace(",", "", regex=False), errors="coerce")
        if denominator and parsed.notna().sum() / denominator < 0.95:
            return False
        if expected == "integer":
            values = parsed.dropna()
            return values.empty or bool((values == values.round()).all())
        return True
    if expected == "integer":
        if pd.api.types.is_integer_dtype(series.dtype): return True
        if pd.api.types.is_float_dtype(series.dtype):
            values = pd.to_numeric(series, errors="coerce").dropna()
            return values.empty or bool((values == values.round()).all())
        return False
    if expected == "float": return is_real_numeric
    if expected == "boolean": return pd.api.types.is_bool_dtype(series.dtype)
    if expected == "datetime":
        if pd.api.types.is_datetime64_any_dtype(series.dtype): return True
        if family == "string":
            return denominator == 0 or pd.to_datetime(series[non_null], errors="coerce", format="mixed").notna().sum() / denominator >= 0.95
        return False
    if expected in {"categorical", "free_text"} and family == "string": return is_string
    if expected == "id":
        if family == "numeric": return is_real_numeric
        if family == "string": return is_string
    if family == "numeric": return is_real_numeric
    if family == "string": return is_string
    if family == "boolean": return pd.api.types.is_bool_dtype(series.dtype)
    if family == "datetime": return pd.api.types.is_datetime64_any_dtype(series.dtype)
    return True


def main():
    parser = argparse.ArgumentParser(description="Validate data against an embedded SchemaGuard contract")
    parser.add_argument("source", help="CSV, Parquet, or JSON dataset")
    args = parser.parse_args()
    try:
        frame = read_frame(args.source)
        expected = CONTRACT["columns"]
        failures = []
        missing = sorted(set(expected) - set(frame.columns))
        extra = sorted(set(frame.columns) - set(expected))
        if missing: failures.append("Missing columns: " + ", ".join(missing))
        if extra: failures.append("Unexpected columns: " + ", ".join(extra))
        for name, spec in expected.items():
            if name not in frame.columns: continue
            series = frame[name]
            if not type_matches(series, spec): failures.append(f"{name}: type does not match expected {spec.get('type')}")
            null_pct = float(series.isna().mean() * 100) if len(frame) else 0.0
            maximum = float(spec.get("max_null_percentage", 100.0))
            if null_pct > maximum: failures.append(f"{name}: null rate {null_pct:.2f}% exceeds {maximum:.2f}%")
            numeric_source = series
            if spec.get("numeric_text"):
                numeric_source = series.astype("string").str.replace(r"[₹$€,%\s]", "", regex=True).str.replace(",", "", regex=False)
            numeric_values = pd.to_numeric(numeric_source, errors="coerce")
            if pd.api.types.is_complex_dtype(series.dtype):
                numeric_values = pd.Series(float("nan"), index=series.index, dtype="float64")
            bounds = spec.get("numeric_bounds")
            if bounds is not None:
                values = numeric_values
                below, above = int((values < bounds[0]).sum()), int((values > bounds[1]).sum())
                numeric_count = int(numeric_values.notna().sum())
                lower_pct = below / numeric_count * 100 if numeric_count else 0.0
                upper_pct = above / numeric_count * 100 if numeric_count else 0.0
                allowed_lower = float(spec.get("numeric_lower_tail_percentage", 0.0))
                allowed_upper = float(spec.get("numeric_upper_tail_percentage", 0.0))
                if lower_pct > allowed_lower + 1e-9: failures.append(f"{name}: lower bound violation rate {lower_pct:.2f}% exceeds reference {allowed_lower:.2f}%")
                if upper_pct > allowed_upper + 1e-9: failures.append(f"{name}: upper bound violation rate {upper_pct:.2f}% exceeds reference {allowed_upper:.2f}%")
            if spec.get("non_negative"):
                negative = int((numeric_values < 0).sum())
                if negative: failures.append(f"{name}: {negative} negative values")
            allowed = spec.get("allowed_values")
            if allowed is not None:
                invalid = int((series.notna() & ~series.isin(allowed)).sum())
                if invalid: failures.append(f"{name}: {invalid} values outside the allowed category set")
        print(f"Checked {len(frame):,} rows")
        if failures:
            for failure in failures: print("FAIL: " + failure)
            return 1
        print("PASS: contract satisfied")
        return 0
    except Exception as exc:
        print(f"Contract check could not run: {exc}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
'''
        script = script_template.replace("__CONTRACT_JSON__", repr(contract_json))
        destination = Path(path).expanduser()
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(script, encoding="utf-8")
        return destination


def _json_default(value: Any) -> Any:
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.floating):
        return float(value)
    if isinstance(value, np.bool_):
        return bool(value)
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def _quote_ident(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def _duckdb_scan(path: Path) -> str:
    reader = {".csv": "read_csv_auto", ".parquet": "read_parquet", ".json": "read_json_auto"}.get(path.suffix.lower())
    if reader is None:
        raise ValueError(f"Unsupported source type: {path.suffix.lower()}")
    escaped = str(path.resolve()).replace("'", "''")
    return f"{reader}('{escaped}')"


def _is_pandas_string_dtype(series: pd.Series) -> bool:
    return (
        pd.api.types.is_object_dtype(series.dtype)
        or pd.api.types.is_string_dtype(series.dtype)
        or isinstance(series.dtype, pd.CategoricalDtype)
    )


def _is_pandas_real_numeric_dtype(series: pd.Series) -> bool:
    return (
        pd.api.types.is_numeric_dtype(series.dtype)
        and not pd.api.types.is_bool_dtype(series.dtype)
        and not pd.api.types.is_complex_dtype(series.dtype)
    )


def _datetime_parse_rate(series: pd.Series) -> float:
    non_null = series.notna()
    denominator = int(non_null.sum())
    if denominator == 0:
        return 1.0
    parsed = pd.to_datetime(series[non_null], errors="coerce", format="mixed")
    return float(parsed.notna().sum() / denominator)


def _pandas_type_matches(series: pd.Series, spec: dict[str, Any]) -> bool:
    """Apply the same semantic and dtype-family rules used by file backends."""
    semantic = spec.get("type")
    family = spec.get("dtype_family")

    if spec.get("numeric_text"):
        cleaned = (
            series.astype("string")
            .str.replace(r"[₹$€,%\s]", "", regex=True)
            .str.replace(",", "", regex=False)
        )
        parsed = pd.to_numeric(cleaned, errors="coerce")
        denominator = int(series.notna().sum())
        if denominator and float(parsed.notna().sum() / denominator) < 0.95:
            return False
        if semantic == "integer":
            values = parsed.dropna()
            return bool(values.empty or (values == values.round()).all())
        return True

    if semantic == "integer":
        if pd.api.types.is_integer_dtype(series.dtype):
            return True
        if pd.api.types.is_float_dtype(series.dtype):
            values = pd.to_numeric(series, errors="coerce").dropna()
            return bool(values.empty or (values == values.round()).all())
        return False
    if semantic == "float":
        return _is_pandas_real_numeric_dtype(series)
    if semantic == "boolean":
        return pd.api.types.is_bool_dtype(series.dtype)
    if semantic == "datetime":
        return (
            pd.api.types.is_datetime64_any_dtype(series.dtype)
            or (family == "string" and _datetime_parse_rate(series) >= 0.95)
        )
    if semantic in {"categorical", "free_text"} and family == "string":
        return _is_pandas_string_dtype(series)
    if semantic == "id":
        if family == "numeric":
            return _is_pandas_real_numeric_dtype(series)
        if family == "string":
            return _is_pandas_string_dtype(series)
    if family == "numeric":
        return _is_pandas_real_numeric_dtype(series)
    if family == "string":
        return _is_pandas_string_dtype(series)
    if family == "boolean":
        return pd.api.types.is_bool_dtype(series.dtype)
    if family == "datetime":
        return pd.api.types.is_datetime64_any_dtype(series.dtype)
    return True


def _check_frame(frame: pd.DataFrame, contract: DataContract) -> CheckResult:
    if not frame.columns.is_unique:
        raise ValueError("DataFrame column names must be unique")
    if any(type(name) is not str for name in frame.columns):
        raise TypeError("DataFrame column names must be strings")
    failures: list[str] = []
    expected = set(contract.columns)
    actual = set(map(str, frame.columns))
    missing, extra = sorted(expected - actual), sorted(actual - expected)
    if missing:
        failures.append(f"Missing columns: {', '.join(missing)}")
    if extra:
        failures.append(f"Unexpected columns: {', '.join(extra)}")

    for name, spec in contract.columns.items():
        if name not in frame.columns:
            continue
        series = frame[name]
        if not _pandas_type_matches(series, spec):
            failures.append(f"Column {name!r} has type {series.dtype}; expected {spec.get('type')}.")
        null_pct = float(series.isna().mean() * 100) if len(frame) else 0.0
        maximum = float(spec.get("max_null_percentage", 100.0))
        if null_pct > maximum + 1e-9:
            failures.append(f"Column {name!r} null rate {null_pct:.2f}% exceeds {maximum:.2f}%.")

        if spec.get("numeric_text"):
            numeric = pd.to_numeric(
                series.astype("string").str.replace(r"[₹$€,%\s]", "", regex=True).str.replace(",", "", regex=False),
                errors="coerce",
            )
        else:
            numeric = pd.to_numeric(series, errors="coerce")
        if pd.api.types.is_complex_dtype(series.dtype):
            # The dtype mismatch is already recorded above; avoid unsupported
            # ordering comparisons on complex values while reporting the rest.
            numeric = pd.Series(np.nan, index=series.index, dtype="float64")
        bounds = spec.get("numeric_bounds")
        if bounds is not None:
            low_count = int((numeric < float(bounds[0])).sum())
            high_count = int((numeric > float(bounds[1])).sum())
            numeric_count = int(numeric.notna().sum())
            low_pct = low_count / numeric_count * 100 if numeric_count else 0.0
            high_pct = high_count / numeric_count * 100 if numeric_count else 0.0
            allowed_low = float(spec.get("numeric_lower_tail_percentage", 0.0))
            allowed_high = float(spec.get("numeric_upper_tail_percentage", 0.0))
            if low_pct > allowed_low + 1e-9:
                failures.append(f"Column {name!r} lower bound violation rate {low_pct:.2f}% exceeds reference {allowed_low:.2f}%.")
            if high_pct > allowed_high + 1e-9:
                failures.append(f"Column {name!r} upper bound violation rate {high_pct:.2f}% exceeds reference {allowed_high:.2f}%.")
        if spec.get("non_negative"):
            negative_count = int((numeric < 0).sum())
            if negative_count:
                failures.append(f"Column {name!r} has {negative_count} negative values.")
        allowed = spec.get("allowed_values")
        if allowed is not None:
            invalid_count = int((series.notna() & ~series.isin(allowed)).sum())
            if invalid_count:
                failures.append(f"Column {name!r} has {invalid_count} values outside the allowed category set.")
    return CheckResult(ok=not failures, failures=failures, rows_checked=int(len(frame)))


def _duckdb_type_kind(actual_type: str) -> str:
    """Classify DuckDB logical types without substring false positives."""
    actual = actual_type.strip().upper()
    # DuckDB renders parameterized types such as DECIMAL(18, 2) and
    # TIMESTAMP WITH TIME ZONE. Match type names at the beginning, not as
    # arbitrary substrings (for example, POINT contains the letters INT).
    if actual.startswith((
        "VARCHAR", "STRING", "CHAR", "TEXT", "ENUM", "BLOB", "BIT"
    )):
        return "string" if not actual.startswith(("BLOB", "BIT")) else "other"
    if actual == "BOOLEAN" or actual.startswith("BOOL"):
        return "boolean"
    if actual.startswith(("DATE", "TIME", "TIMESTAMP")):
        return "datetime"
    if actual.startswith("INTERVAL"):
        return "other"
    integer_types = (
        "TINYINT", "SMALLINT", "INTEGER", "BIGINT", "HUGEINT",
        "UTINYINT", "USMALLINT", "UINTEGER", "UBIGINT", "UHUGEINT",
        "INT1", "INT2", "INT4", "INT8", "UINT1", "UINT2", "UINT4", "UINT8",
    )
    if actual.startswith(integer_types):
        return "integer"
    if actual.startswith(("FLOAT", "FLOAT4", "FLOAT8", "REAL", "DOUBLE", "DECIMAL", "NUMERIC", "BIGNUM")):
        return "numeric"
    return "other"


def _duckdb_type_matches(actual_type: str, spec: dict[str, Any]) -> bool:
    kind = _duckdb_type_kind(actual_type)
    expected = spec.get("type")
    family = spec.get("dtype_family")

    if spec.get("numeric_text"):
        return kind in {"string", "integer", "numeric"}
    if expected == "integer":
        # Numeric storage is allowed only if the row-level check also verifies
        # that every non-null value is integral.
        return kind in {"integer", "numeric"}
    if expected == "float":
        return kind in {"integer", "numeric"}
    if expected == "boolean":
        return kind == "boolean"
    if expected == "datetime":
        return kind == "datetime" or (family == "string" and kind == "string")
    if expected in {"categorical", "free_text"} and family == "string":
        return kind == "string"
    if expected == "id":
        if family == "numeric":
            return kind in {"integer", "numeric"}
        if family == "string":
            return kind == "string"
    if family == "numeric":
        return kind in {"integer", "numeric"}
    if family == "string":
        return kind == "string"
    if family == "boolean":
        return kind == "boolean"
    if family == "datetime":
        return kind == "datetime"
    return True


def _duckdb_check(path: Path, contract: DataContract, duckdb: Any) -> CheckResult:
    """Use metadata plus one aggregate row scan for every row-level rule."""
    connection = duckdb.connect(database=":memory:")
    try:
        scan = _duckdb_scan(path)
        description = connection.execute(f"DESCRIBE SELECT * FROM {scan}").fetchall()
        actual_columns = {str(row[0]): str(row[1]) for row in description}
        failures: list[str] = []
        expected_columns = set(contract.columns)
        missing, extra = sorted(expected_columns - set(actual_columns)), sorted(set(actual_columns) - expected_columns)
        if missing:
            failures.append(f"Missing columns: {', '.join(missing)}")
        if extra:
            failures.append(f"Unexpected columns: {', '.join(extra)}")

        expressions = ["COUNT(*) AS total_rows"]
        checks: list[tuple[str, str, Any]] = []
        index = 0
        for name, spec in contract.columns.items():
            if name not in actual_columns:
                continue
            actual_kind = _duckdb_type_kind(actual_columns[name])
            if not _duckdb_type_matches(actual_columns[name], spec):
                failures.append(f"Column {name!r} has type {actual_columns[name]}; expected {spec.get('type')}.")
            numeric_validatable = bool(spec.get("numeric_text")) or actual_kind in {"integer", "numeric"}
            column = _quote_ident(name)
            null_alias = f"v{index}"
            expressions.append(f"COUNT(*) FILTER (WHERE {column} IS NULL) AS {null_alias}")
            checks.append((null_alias, "null", (name, spec)))
            index += 1

            numeric_expr = f"TRY_CAST({column} AS DOUBLE)"
            numeric_count_alias: str | None = None
            if spec.get("numeric_text"):
                numeric_expr = f"TRY_CAST(regexp_replace(CAST({column} AS VARCHAR), '[₹$€,%\\s]', '', 'g') AS DOUBLE)"
                parsed_alias = f"v{index}"
                expressions.append(
                    f"COUNT(*) FILTER (WHERE {column} IS NOT NULL AND {numeric_expr} IS NOT NULL) AS {parsed_alias}"
                )
                checks.append((parsed_alias, "numeric_text", (name, null_alias)))
                numeric_count_alias = parsed_alias
                index += 1
                if spec.get("type") == "integer":
                    integer_alias = f"v{index}"
                    expressions.append(
                        f"COUNT(*) FILTER (WHERE {column} IS NOT NULL AND {numeric_expr} IS NOT NULL AND {numeric_expr} != FLOOR({numeric_expr})) AS {integer_alias}"
                    )
                    checks.append((integer_alias, "integer_values", name))
                    index += 1
            elif spec.get("type") == "datetime" and spec.get("dtype_family") == "string":
                parsed_alias = f"v{index}"
                parsed_datetime = f"TRY_CAST({column} AS TIMESTAMP)"
                expressions.append(
                    f"COUNT(*) FILTER (WHERE {column} IS NOT NULL AND {parsed_datetime} IS NOT NULL) AS {parsed_alias}"
                )
                checks.append((parsed_alias, "datetime_text", (name, null_alias)))
                index += 1
            elif spec.get("type") == "integer" and actual_kind == "numeric":
                integer_alias = f"v{index}"
                expressions.append(
                    f"COUNT(*) FILTER (WHERE {column} IS NOT NULL AND TRY_CAST({column} AS DOUBLE) != FLOOR(TRY_CAST({column} AS DOUBLE))) AS {integer_alias}"
                )
                checks.append((integer_alias, "integer_values", name))
                index += 1
            bounds = spec.get("numeric_bounds")
            if bounds is not None and numeric_validatable:
                if numeric_count_alias is None:
                    numeric_count_alias = f"v{index}"
                    expressions.append(
                        f"COUNT(*) FILTER (WHERE {numeric_expr} IS NOT NULL) AS {numeric_count_alias}"
                    )
                    index += 1
                low_alias, high_alias = f"v{index}", f"v{index + 1}"
                expressions.extend([
                    f"COUNT(*) FILTER (WHERE {numeric_expr} < {float(bounds[0])}) AS {low_alias}",
                    f"COUNT(*) FILTER (WHERE {numeric_expr} > {float(bounds[1])}) AS {high_alias}",
                ])
                detail = (name, spec, numeric_count_alias)
                checks.extend([(low_alias, "low", detail), (high_alias, "high", detail)])
                index += 2
            if spec.get("non_negative") and numeric_validatable:
                negative_alias = f"v{index}"
                expressions.append(f"COUNT(*) FILTER (WHERE {numeric_expr} < 0) AS {negative_alias}")
                checks.append((negative_alias, "negative", name))
                index += 1
            allowed = spec.get("allowed_values")
            if allowed is not None:
                values = ", ".join("'" + str(value).replace("'", "''") + "'" for value in allowed)
                category_alias = f"v{index}"
                category_condition = (
                    f"{column} IS NOT NULL AND CAST({column} AS VARCHAR) NOT IN ({values})"
                    if values else f"{column} IS NOT NULL"
                )
                expressions.append(
                    f"COUNT(*) FILTER (WHERE {category_condition}) AS {category_alias}"
                )
                checks.append((category_alias, "category", name))
                index += 1

        result = connection.execute(f"SELECT {', '.join(expressions)} FROM {scan}").fetchone()
        rows_checked = int(result[0]) if result else 0
        positions = {item[0]: position for position, item in enumerate(connection.description)}
        for alias, kind, detail in checks:
            count = int(result[positions[alias]])
            if kind == "integer_values":
                if count:
                    failures.append(
                        f"Column {detail!r} contains {count} non-integral values; expected integer values."
                    )
                continue
            if kind in {"numeric_text", "datetime_text"}:
                name, null_alias = detail
                null_count = int(result[positions[null_alias]])
                non_null_count = rows_checked - null_count
                parse_rate = count / non_null_count if non_null_count else 1.0
                if parse_rate < 0.95:
                    label = "numeric" if kind == "numeric_text" else "datetime"
                    failures.append(
                        f"Column {name!r} has only {parse_rate:.2%} parseable {label} values; expected at least 95.00%."
                    )
                continue
            if not count:
                continue
            if kind == "null":
                name, spec = detail
                percentage = count / rows_checked * 100 if rows_checked else 0.0
                maximum = float(spec.get("max_null_percentage", 100.0))
                if percentage > maximum + 1e-9:
                    failures.append(f"Column {name!r} null rate {percentage:.2f}% exceeds {maximum:.2f}%.")
            elif kind == "low":
                name, spec, numeric_count_alias = detail
                numeric_count = int(result[positions[numeric_count_alias]])
                percentage = count / numeric_count * 100 if numeric_count else 0.0
                allowed = float(spec.get("numeric_lower_tail_percentage", 0.0))
                if percentage > allowed + 1e-9:
                    failures.append(f"Column {name!r} lower bound violation rate {percentage:.2f}% exceeds reference {allowed:.2f}%.")
            elif kind == "high":
                name, spec, numeric_count_alias = detail
                numeric_count = int(result[positions[numeric_count_alias]])
                percentage = count / numeric_count * 100 if numeric_count else 0.0
                allowed = float(spec.get("numeric_upper_tail_percentage", 0.0))
                if percentage > allowed + 1e-9:
                    failures.append(f"Column {name!r} upper bound violation rate {percentage:.2f}% exceeds reference {allowed:.2f}%.")
            elif kind == "negative":
                failures.append(f"Column {detail!r} has {count} negative values.")
            elif kind == "category":
                failures.append(f"Column {detail!r} has {count} values outside the allowed category set.")
        return CheckResult(ok=not failures, failures=failures, rows_checked=rows_checked)
    finally:
        connection.close()


def check(source: Any, contract: DataContract) -> CheckResult:
    """Validate a DataFrame or supported local file against a contract."""
    if not isinstance(contract, DataContract):
        raise TypeError("contract must be a DataContract")
    contract.validate()
    if isinstance(source, pd.DataFrame):
        return _check_frame(source, contract)
    if not isinstance(source, str | os.PathLike):
        raise TypeError("source must be a pandas DataFrame or a file path")
    path = Path(source).expanduser()
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(path)
    try:
        import duckdb
    except ImportError:
        duckdb = None
    if duckdb is not None:
        return _duckdb_check(path, contract, duckdb)
    if path.suffix.lower() == ".csv":
        frame = pd.read_csv(path)
    elif path.suffix.lower() == ".parquet":
        frame = pd.read_parquet(path)
    elif path.suffix.lower() == ".json":
        try:
            frame = pd.read_json(path, lines=True)
        except ValueError:
            frame = pd.read_json(path)
    else:
        raise ValueError(f"Unsupported source type: {path.suffix.lower()}")
    return _check_frame(frame, contract)
