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
            elif (
                pd.api.types.is_object_dtype(series.dtype)
                or pd.api.types.is_string_dtype(series.dtype)
                or isinstance(series.dtype, pd.CategoricalDtype)
            ):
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
            if semantic_type in {"integer", "float"} or info.get("numeric_text"):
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
            elif semantic_type == "categorical":
                values = series.dropna().unique().tolist()
                if len(values) <= 500:
                    spec["allowed_values"] = [
                        value.item() if isinstance(value, np.generic) else value for value in values
                    ]
            contract_columns[name] = spec
        return cls(
            columns=contract_columns,
            source_rows=int(report.overview.get("row_count", len(sample))),
            metadata={"generated_from_sample_rows": int(len(sample))},
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "source_rows": self.source_rows,
            "metadata": self.metadata,
            "columns": self.columns,
        }

    def save(self, path: str | os.PathLike[str]) -> Path:
        destination = Path(path).expanduser()
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(self.to_dict(), indent=2, default=_json_default), encoding="utf-8"
        )
        return destination

    @classmethod
    def load(cls, path: str | os.PathLike[str]) -> DataContract:
        payload = json.loads(Path(path).expanduser().read_text(encoding="utf-8"))
        return cls(
            columns=payload["columns"],
            version=int(payload.get("version", 1)),
            source_rows=int(payload.get("source_rows", 0)),
            metadata=payload.get("metadata", {}),
        )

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
    if spec.get("numeric_text"):
        parsed = pd.to_numeric(series.astype("string").str.replace(r"[₹$€,%\s]", "", regex=True).str.replace(",", "", regex=False), errors="coerce")
        return parsed.notna().sum() >= series.notna().sum() * 0.95
    if expected == "integer":
        if pd.api.types.is_integer_dtype(series.dtype): return True
        if pd.api.types.is_float_dtype(series.dtype):
            values = pd.to_numeric(series, errors="coerce").dropna()
            return values.empty or bool((values == values.round()).all())
        return False
    if expected == "float": return pd.api.types.is_numeric_dtype(series.dtype)
    if expected == "boolean": return pd.api.types.is_bool_dtype(series.dtype)
    if expected == "datetime":
        if pd.api.types.is_datetime64_any_dtype(series.dtype): return True
        return pd.to_datetime(series, errors="coerce", format="mixed").notna().sum() >= series.notna().sum() * 0.95
    if expected in {"categorical", "free_text"} and spec.get("dtype_family") == "string":
        return pd.api.types.is_object_dtype(series.dtype) or pd.api.types.is_string_dtype(series.dtype) or isinstance(series.dtype, pd.CategoricalDtype)
    if expected == "id" and spec.get("dtype_family") == "numeric":
        return pd.api.types.is_numeric_dtype(series.dtype)
    if expected == "id" and spec.get("dtype_family") == "string":
        return pd.api.types.is_object_dtype(series.dtype) or pd.api.types.is_string_dtype(series.dtype)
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
            bounds = spec.get("numeric_bounds")
            if bounds is not None:
                values = numeric_values
                below, above = int((values < bounds[0]).sum()), int((values > bounds[1]).sum())
                lower_pct = below / len(frame) * 100 if len(frame) else 0.0
                upper_pct = above / len(frame) * 100 if len(frame) else 0.0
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
    reader = {".csv": "read_csv_auto", ".parquet": "read_parquet", ".json": "read_json_auto"}.get(
        path.suffix.lower()
    )
    if reader is None:
        raise ValueError(f"Unsupported source type: {path.suffix.lower()}")
    escaped = str(path.resolve()).replace("'", "''")
    return f"{reader}('{escaped}')"


def _pandas_type_matches(series: pd.Series, spec: dict[str, Any]) -> bool:
    semantic = spec.get("type")
    if spec.get("numeric_text"):
        cleaned = (
            series.astype("string")
            .str.replace(r"[₹$€,%\s]", "", regex=True)
            .str.replace(",", "", regex=False)
        )
        parsed = pd.to_numeric(cleaned, errors="coerce")
        return int(parsed.notna().sum()) >= int(series.notna().sum() * 0.95)
    if semantic == "integer":
        if pd.api.types.is_integer_dtype(series.dtype):
            return True
        if pd.api.types.is_float_dtype(series.dtype):
            values = pd.to_numeric(series, errors="coerce").dropna()
            return bool(values.empty or np.allclose(values, np.round(values)))
        return False
    if semantic == "float":
        return pd.api.types.is_numeric_dtype(series.dtype)
    if semantic == "boolean":
        return pd.api.types.is_bool_dtype(series.dtype)
    if semantic == "datetime":
        return pd.api.types.is_datetime64_any_dtype(series.dtype)
    return True


def _check_frame(frame: pd.DataFrame, contract: DataContract) -> CheckResult:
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
            failures.append(
                f"Column {name!r} has type {series.dtype}; expected {spec.get('type')}."
            )
        null_pct = float(series.isna().mean() * 100) if len(frame) else 0.0
        maximum = float(spec.get("max_null_percentage", 100.0))
        if null_pct > maximum + 1e-9:
            failures.append(f"Column {name!r} null rate {null_pct:.2f}% exceeds {maximum:.2f}%.")

        if spec.get("numeric_text"):
            numeric = pd.to_numeric(
                series.astype("string")
                .str.replace(r"[₹$€,%\s]", "", regex=True)
                .str.replace(",", "", regex=False),
                errors="coerce",
            )
        else:
            numeric = pd.to_numeric(series, errors="coerce")
        bounds = spec.get("numeric_bounds")
        if bounds is not None:
            low_count = int((numeric < float(bounds[0])).sum())
            high_count = int((numeric > float(bounds[1])).sum())
            low_pct = low_count / len(frame) * 100 if len(frame) else 0.0
            high_pct = high_count / len(frame) * 100 if len(frame) else 0.0
            allowed_low = float(spec.get("numeric_lower_tail_percentage", 0.0))
            allowed_high = float(spec.get("numeric_upper_tail_percentage", 0.0))
            if low_pct > allowed_low + 1e-9:
                failures.append(
                    f"Column {name!r} lower bound violation rate {low_pct:.2f}% exceeds reference {allowed_low:.2f}%."
                )
            if high_pct > allowed_high + 1e-9:
                failures.append(
                    f"Column {name!r} upper bound violation rate {high_pct:.2f}% exceeds reference {allowed_high:.2f}%."
                )
        if spec.get("non_negative"):
            negative_count = int((numeric < 0).sum())
            if negative_count:
                failures.append(f"Column {name!r} has {negative_count} negative values.")
        allowed = spec.get("allowed_values")
        if allowed is not None:
            invalid_count = int((series.notna() & ~series.isin(allowed)).sum())
            if invalid_count:
                failures.append(
                    f"Column {name!r} has {invalid_count} values outside the allowed category set."
                )
    return CheckResult(ok=not failures, failures=failures, rows_checked=int(len(frame)))


def _duckdb_type_matches(actual_type: str, spec: dict[str, Any]) -> bool:
    actual = actual_type.upper()
    expected = spec.get("type")
    if spec.get("numeric_text"):
        return any(
            token in actual
            for token in ("VARCHAR", "STRING", "CHAR", "INT", "DECIMAL", "DOUBLE", "FLOAT")
        )
    if expected == "integer":
        return any(token in actual for token in ("INT",)) and "INTERVAL" not in actual
    if expected == "float":
        return any(token in actual for token in ("INT", "FLOAT", "DOUBLE", "DECIMAL", "REAL"))
    if expected == "boolean":
        return "BOOL" in actual
    if expected == "datetime":
        return any(token in actual for token in ("DATE", "TIME"))
    if expected in {"categorical", "free_text"} and spec.get("dtype_family") == "string":
        return any(token in actual for token in ("VARCHAR", "STRING", "CHAR"))
    if expected == "id" and spec.get("dtype_family") == "numeric":
        return any(token in actual for token in ("INT", "FLOAT", "DOUBLE", "DECIMAL", "REAL"))
    if expected == "id" and spec.get("dtype_family") == "string":
        return any(token in actual for token in ("VARCHAR", "STRING", "CHAR"))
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
        missing, extra = (
            sorted(expected_columns - set(actual_columns)),
            sorted(set(actual_columns) - expected_columns),
        )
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
            if not _duckdb_type_matches(actual_columns[name], spec):
                failures.append(
                    f"Column {name!r} has type {actual_columns[name]}; expected {spec.get('type')}."
                )
            column = _quote_ident(name)
            null_alias = f"v{index}"
            expressions.append(f"COUNT(*) FILTER (WHERE {column} IS NULL) AS {null_alias}")
            checks.append((null_alias, "null", (name, spec)))
            index += 1

            numeric_expr = f"TRY_CAST({column} AS DOUBLE)"
            if spec.get("numeric_text"):
                numeric_expr = f"TRY_CAST(regexp_replace(CAST({column} AS VARCHAR), '[₹$€,%\\s]', '', 'g') AS DOUBLE)"
            bounds = spec.get("numeric_bounds")
            if bounds is not None:
                low_alias, high_alias = f"v{index}", f"v{index + 1}"
                expressions.extend(
                    [
                        f"COUNT(*) FILTER (WHERE {column} IS NOT NULL AND {numeric_expr} < {float(bounds[0])}) AS {low_alias}",
                        f"COUNT(*) FILTER (WHERE {column} IS NOT NULL AND {numeric_expr} > {float(bounds[1])}) AS {high_alias}",
                    ]
                )
                checks.extend(
                    [(low_alias, "low", (name, spec)), (high_alias, "high", (name, spec))]
                )
                index += 2
            if spec.get("non_negative"):
                negative_alias = f"v{index}"
                expressions.append(
                    f"COUNT(*) FILTER (WHERE {numeric_expr} < 0) AS {negative_alias}"
                )
                checks.append((negative_alias, "negative", name))
                index += 1
            allowed = spec.get("allowed_values")
            if allowed is not None:
                values = ", ".join("'" + str(value).replace("'", "''") + "'" for value in allowed)
                category_alias = f"v{index}"
                category_condition = (
                    f"{column} IS NOT NULL AND CAST({column} AS VARCHAR) NOT IN ({values})"
                    if values
                    else f"{column} IS NOT NULL"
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
            if not count:
                continue
            if kind == "null":
                name, spec = detail
                percentage = count / rows_checked * 100 if rows_checked else 0.0
                maximum = float(spec.get("max_null_percentage", 100.0))
                if percentage > maximum + 1e-9:
                    failures.append(
                        f"Column {name!r} null rate {percentage:.2f}% exceeds {maximum:.2f}%."
                    )
            elif kind == "low":
                name, spec = detail
                percentage = count / rows_checked * 100 if rows_checked else 0.0
                allowed = float(spec.get("numeric_lower_tail_percentage", 0.0))
                if percentage > allowed + 1e-9:
                    failures.append(
                        f"Column {name!r} lower bound violation rate {percentage:.2f}% exceeds reference {allowed:.2f}%."
                    )
            elif kind == "high":
                name, spec = detail
                percentage = count / rows_checked * 100 if rows_checked else 0.0
                allowed = float(spec.get("numeric_upper_tail_percentage", 0.0))
                if percentage > allowed + 1e-9:
                    failures.append(
                        f"Column {name!r} upper bound violation rate {percentage:.2f}% exceeds reference {allowed:.2f}%."
                    )
            elif kind == "negative":
                failures.append(f"Column {detail!r} has {count} negative values.")
            elif kind == "category":
                failures.append(
                    f"Column {detail!r} has {count} values outside the allowed category set."
                )
        return CheckResult(ok=not failures, failures=failures, rows_checked=rows_checked)
    finally:
        connection.close()


def check(source: Any, contract: DataContract) -> CheckResult:
    """Validate a DataFrame or supported local file against a contract."""
    if not isinstance(contract, DataContract):
        raise TypeError("contract must be a DataContract")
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
