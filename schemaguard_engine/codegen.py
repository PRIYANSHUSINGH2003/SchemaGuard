"""Generate standalone pandas or Polars cleaning scripts from profile evidence."""

from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from importlib.util import find_spec
from pathlib import Path
from typing import Any
from uuid import UUID

import numpy as np
import pandas as pd

from schemaguard_engine.planner import PlanStep, create_plan
from schemaguard_engine.profiler import analyze


@dataclass(slots=True)
class GeneratedCode:
    """Generated script plus the plan and parity-validation metadata."""

    code: str
    engine: str
    plan: list[PlanStep] = field(default_factory=list)
    validation: dict[str, Any] = field(default_factory=dict)

    def save(self, path: str | os.PathLike[str]) -> Path:
        destination = Path(path).expanduser()
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(self.code, encoding="utf-8")
        return destination


def _python_literal(value: Any) -> str:
    """Serialize only inert scalar values into generated Python source.

    Calling ``repr`` on an arbitrary object is unsafe: its implementation can
    return executable Python source.  Generated scripts are executed during
    optional parity validation, so accepting arbitrary object representations
    here would turn ``clean(validate=True)`` into a code-execution boundary.
    """
    if isinstance(value, np.generic):
        value = value.item()
    if value is pd.NA or value is None:
        return "None"
    if type(value) is pd.Timestamp:
        return f"pd.Timestamp({value.isoformat()!r})"
    if type(value) is datetime:
        return f"datetime.fromisoformat({value.isoformat()!r})"
    if type(value) is date:
        return f"date.fromisoformat({value.isoformat()!r})"
    if type(value) is float and not np.isfinite(value):
        return "None"
    if type(value) in {str, int, float, bool, bytes}:
        return repr(value)
    raise TypeError(
        "Cannot embed fill value of unsupported type "
        f"{type(value).__name__}; normalize it to a string or numeric scalar first."
    )


def _polars_literal(value: Any) -> str:
    """Serialize a safe scalar for a standalone Polars script."""
    if type(value) is pd.Timestamp:
        return f"datetime.fromisoformat({value.isoformat()!r})"
    return _python_literal(value)



def _execute_generated_transform(
    code: str,
    sample: pd.DataFrame,
    engine: str,
    *,
    timeout_seconds: int = 60,
) -> pd.DataFrame:
    """Run the generated transform in a short-lived child Python process."""
    validation_sample = sample.copy(deep=True).reset_index(drop=True)
    validation_sample.attrs = {}

    wrapper = r'''\
import base64
import json
import math
import runpy
import sys
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from uuid import UUID

import numpy as np
import pandas as pd

script_path, input_path, output_path, engine = sys.argv[1:]
namespace = runpy.run_path(script_path, run_name="_schemaguard_generated_validation")
frame = pd.read_pickle(input_path)
if engine == "pandas":
    result = namespace["transform"](frame)
elif engine == "polars":
    import polars as pl
    compatible = frame.astype(object).where(frame.notna(), None)
    lazy_frame = pl.DataFrame(compatible.to_dict(orient="list")).lazy()
    result = namespace["transform"](lazy_frame).collect()
    result = pd.DataFrame(result.to_dict(as_series=False))
else:
    raise ValueError("unsupported validation engine")
if not isinstance(result, pd.DataFrame):
    raise TypeError("generated transform must return a pandas DataFrame")

def encode(value):
    if value is None or value is pd.NA or value is pd.NaT:
        return None
    if isinstance(value, np.generic):
        value = value.item()
    if value is None or value is pd.NA or value is pd.NaT:
        return None
    value_type = type(value)
    if value_type is pd.Timestamp:
        return {"__sg_type__": "timestamp", "value": value.isoformat()}
    if value_type is pd.Timedelta:
        return {"__sg_type__": "pandas_timedelta_ns", "value": int(value.value)}
    if value_type is datetime:
        return {"__sg_type__": "datetime", "value": value.isoformat()}
    if value_type is date:
        return {"__sg_type__": "date", "value": value.isoformat()}
    if value_type is time:
        return {"__sg_type__": "time", "value": value.isoformat()}
    if value_type is timedelta:
        return {"__sg_type__": "timedelta_us", "value": int(value.total_seconds() * 1_000_000)}
    if value_type is Decimal:
        return {"__sg_type__": "decimal", "value": str(value)}
    if value_type is UUID:
        return {"__sg_type__": "uuid", "value": str(value)}
    if value_type is bytes:
        return {"__sg_type__": "bytes", "value": base64.b64encode(value).decode("ascii")}
    if value_type is float and not math.isfinite(value):
        return {"__sg_type__": "float", "value": repr(value)}
    if value_type in {str, int, float, bool}:
        return value
    raise TypeError("unsupported generated result scalar type: " + value_type.__name__)

payload = {
    "columns": [str(column) for column in result.columns],
    "data": [[encode(value) for value in row] for row in result.itertuples(index=False, name=None)],
}
with open(output_path, "w", encoding="utf-8") as output_file:
    json.dump(payload, output_file, allow_nan=False)
''' 
    with tempfile.TemporaryDirectory(prefix="schemaguard-validate-") as directory:
        temp_dir = Path(directory)
        script_path = temp_dir / "generated_cleaner.py"
        input_path = temp_dir / "sample.pkl"
        output_path = temp_dir / "result.json"
        script_path.write_text(code, encoding="utf-8")
        validation_sample.to_pickle(input_path)

        allowed_environment = (
            "PATH",
            "SYSTEMROOT",
            "WINDIR",
            "TEMP",
            "TMP",
            "LD_LIBRARY_PATH",
            "DYLD_LIBRARY_PATH",
        )
        child_env = {key: os.environ[key] for key in allowed_environment if key in os.environ}
        python_paths = [path for path in sys.path if path]
        if python_paths:
            child_env["PYTHONPATH"] = os.pathsep.join(python_paths)
        command = [
            sys.executable,
            "-c",
            wrapper,
            str(script_path),
            str(input_path),
            str(output_path),
            engine,
        ]
        try:
            completed = subprocess.run(
                command,
                check=False,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                env=child_env,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(
                f"Generated {engine} script validation exceeded {timeout_seconds} seconds"
            ) from exc
        if completed.returncode != 0:
            detail = completed.stderr.strip() or completed.stdout.strip() or "no diagnostic output"
            raise RuntimeError(
                f"Generated {engine} script validation subprocess failed: {detail[-4000:]}"
            )
        if not output_path.is_file():
            raise RuntimeError("Generated script validation did not produce an output frame")
        payload = json.loads(output_path.read_text(encoding="utf-8"))

        def decode(value: Any) -> Any:
            if not isinstance(value, dict) or "__sg_type__" not in value:
                return value
            kind = value["__sg_type__"]
            raw = value["value"]
            if kind == "timestamp":
                return pd.Timestamp(raw)
            if kind == "pandas_timedelta_ns":
                return pd.Timedelta(raw, unit="ns")
            if kind == "datetime":
                return datetime.fromisoformat(raw)
            if kind == "date":
                return date.fromisoformat(raw)
            if kind == "time":
                return time.fromisoformat(raw)
            if kind == "timedelta_us":
                return timedelta(microseconds=raw)
            if kind == "decimal":
                return Decimal(raw)
            if kind == "uuid":
                return UUID(raw)
            if kind == "bytes":
                return base64.b64decode(raw, validate=True)
            if kind == "float":
                return float(raw)
            raise RuntimeError(f"Generated script validation returned an unknown scalar type: {kind}")

        if type(payload) is not dict or type(payload.get("columns")) is not list or type(payload.get("data")) is not list:
            raise RuntimeError("Generated script validation returned malformed JSON data")
        rows = [[decode(value) for value in row] for row in payload["data"]]
        if any(len(row) != len(payload["columns"]) for row in rows):
            raise RuntimeError("Generated script validation returned inconsistent row widths")
        return pd.DataFrame(rows, columns=payload["columns"])


def _assert_value_parity(actual: pd.DataFrame, expected: pd.DataFrame) -> None:
    """Assert semantic equality of generated and reference sample results."""
    try:
        # Index values are not represented by the generated Polars DataFrame;
        # compare row order and cell values while allowing backend dtype changes.
        pd.testing.assert_frame_equal(
            actual.reset_index(drop=True),
            expected.reset_index(drop=True),
            check_dtype=False,
            check_exact=False,
            rtol=1e-6,
            atol=1e-8,
            check_names=True,
        )
    except AssertionError as exc:
        raise RuntimeError(
            "Generated cleaning script failed value-level parity validation: "
            f"{exc}"
        ) from exc


def _fill_values(sample: pd.DataFrame, report: Any, plan: list[PlanStep]) -> dict[str, Any]:
    fill_step = next((step for step in plan if step.operation == "fill_nulls"), None)
    if fill_step is None:
        return {}
    values: dict[str, Any] = {}
    for column in fill_step.columns:
        series = sample[column]
        semantic_type = report.columns[column].get("semantic_type")
        if semantic_type in {"integer", "float"} or report.columns[column].get("numeric_text"):
            if report.columns[column].get("numeric_text"):
                normalized = (
                    series.astype("string")
                    .str.replace(r"[₹$€,%\s]", "", regex=True)
                    .str.replace(",", "", regex=False)
                )
                numeric = pd.to_numeric(normalized, errors="coerce")
            else:
                numeric = pd.to_numeric(series, errors="coerce")
            if numeric.notna().any():
                values[column] = float(numeric.median())
        else:
            normalized = series.dropna().map(lambda value: value.strip() if isinstance(value, str) else value)
            modes = normalized.mode()
            if not modes.empty:
                value = modes.iloc[0]
                if isinstance(value, np.generic):
                    value = value.item()
                values[column] = value
            else:
                values[column] = "__MISSING__"
    return values


def _apply_plan_pandas(
    frame: pd.DataFrame,
    plan: list[PlanStep],
    fill_values: dict[str, Any],
) -> pd.DataFrame:
    df = frame.copy()
    for step in plan:
        columns = [column for column in step.columns if column in df.columns]
        if step.operation in {"drop_ids", "drop_high_missing", "drop_leakage"}:
            df = df.drop(columns=columns, errors="ignore")
        elif step.operation == "cast_numeric_text":
            for column in columns:
                cleaned = df[column].astype("string").str.replace(r"[₹$€,%\s]", "", regex=True)
                cleaned = cleaned.str.replace(",", "", regex=False).str.strip()
                df[column] = pd.to_numeric(cleaned, errors="coerce")
        elif step.operation == "normalize_text":
            for column in columns:
                if pd.api.types.is_object_dtype(df[column].dtype) or pd.api.types.is_string_dtype(df[column].dtype):
                    df[column] = df[column].map(lambda value: value.strip() if isinstance(value, str) else value)
        elif step.operation == "drop_duplicates":
            df = df.drop_duplicates()
        elif step.operation == "fill_nulls":
            for column in columns:
                if column in fill_values:
                    df[column] = df[column].fillna(fill_values[column])
    return df


def _pandas_script(
    source_default: str | None,
    output_default: str,
    plan: list[PlanStep],
    fill_values: dict[str, Any],
) -> str:
    lines = [
        '"""Standalone SchemaGuard cleaning script. Requires pandas and a file reader engine."""',
        "from datetime import date, datetime",
        "from pathlib import Path",
        "import argparse",
        "import pandas as pd",
        "",
        f"DEFAULT_INPUT = {source_default!r}",
        f"DEFAULT_OUTPUT = {output_default!r}",
        "",
        "def transform(df):",
        '    """Apply the profiled, deterministic cleaning plan to a DataFrame."""',
        "    df = df.copy()",
    ]
    if not plan:
        lines.append("    # No changes were recommended by the profile; preserve the input rows and columns.")
    for step in plan:
        columns = step.columns
        if step.operation in {"drop_ids", "drop_high_missing", "drop_leakage"}:
            reason = {
                "drop_ids": "Identifier-like columns can act as row keys rather than generalizable features.",
                "drop_high_missing": "These columns have at least 50% missing values in the profile sample.",
                "drop_leakage": "These columns showed unusually strong single-feature target predictiveness.",
            }[step.operation]
            lines.append(f"    # {reason} Review this decision if these columns are required downstream.")
            lines.append(f"    df = df.drop(columns={columns!r}, errors='ignore')")
        elif step.operation == "cast_numeric_text":
            lines.append("    # Normalize currency marks, grouping commas, percent signs, and spaces before numeric parsing.")
            for column in columns:
                lines.append(
                    f"    if {column!r} in df.columns:"
                    f"\n        cleaned = df[{column!r}].astype('string').str.replace(r'[₹$€,%\\s]', '', regex=True)"
                    f"\n        cleaned = cleaned.str.replace(',', '', regex=False).str.strip()"
                    f"\n        df[{column!r}] = pd.to_numeric(cleaned, errors='coerce')"
                )
        elif step.operation == "normalize_text":
            lines.append("    # Trim accidental surrounding whitespace without changing non-string values.")
            for column in columns:
                lines.append(
                    f"    if {column!r} in df.columns and (pd.api.types.is_object_dtype(df[{column!r}].dtype) "
                    f"or pd.api.types.is_string_dtype(df[{column!r}].dtype)):\n"
                    f"        df[{column!r}] = df[{column!r}].map(lambda value: value.strip() if isinstance(value, str) else value)"
                )
        elif step.operation == "drop_duplicates":
            lines.append("    # Remove exact duplicate rows detected by the source profile.")
            lines.append("    df = df.drop_duplicates()")
        elif step.operation == "fill_nulls":
            lines.append("    # Fill remaining nulls using sample-derived median/mode values to keep behavior reproducible.")
            for column in columns:
                if column in fill_values:
                    lines.append(
                        f"    if {column!r} in df.columns:\n"
                        f"        df[{column!r}] = df[{column!r}].fillna({_python_literal(fill_values[column])})"
                    )
    lines.extend([
        "    return df",
        "",
        "def read_source(path):",
        "    suffix = Path(path).suffix.lower()",
        "    if suffix == '.csv':",
        "        return pd.read_csv(path, keep_default_na=False, na_values=[''])",
        "    if suffix == '.parquet':",
        "        return pd.read_parquet(path)",
        "    if suffix == '.json':",
        "        try:",
        "            return pd.read_json(path, lines=True)",
        "        except ValueError:",
        "            return pd.read_json(path)",
        "    raise ValueError(f'Unsupported input file type: {suffix}')",
        "",
        "def main():",
        "    parser = argparse.ArgumentParser(description='Apply the generated SchemaGuard cleaning plan.')",
        "    parser.add_argument('input', nargs='?', default=DEFAULT_INPUT, help='CSV, Parquet, or JSON input file')",
        "    parser.add_argument('-o', '--output', default=DEFAULT_OUTPUT, help='Cleaned output file')",
        "    args = parser.parse_args()",
        "    if not args.input:",
        "        parser.error('provide an input path (this script was generated from an in-memory DataFrame)')",
        "    cleaned = transform(read_source(args.input))",
        "    suffix = Path(args.output).suffix.lower()",
        "    if suffix == '.csv':",
        "        cleaned.to_csv(args.output, index=False)",
        "    elif suffix == '.parquet':",
        "        cleaned.to_parquet(args.output, index=False)",
        "    elif suffix == '.json':",
        "        cleaned.to_json(args.output, orient='records', lines=True)",
        "    else:",
        "        raise ValueError(f'Unsupported output file type: {suffix}')",
        "    print(f'Wrote {len(cleaned):,} rows and {len(cleaned.columns):,} columns to {args.output}')",
        "",
        "if __name__ == '__main__':",
        "    main()",
        "",
    ])
    return "\n".join(lines)


def _polars_script(
    source_default: str | None,
    output_default: str,
    report: Any,
    plan: list[PlanStep],
    fill_values: dict[str, Any],
) -> str:
    lines = [
        '"""Standalone SchemaGuard Polars cleaning script. Requires polars."""',
        "from datetime import date, datetime",
        "from pathlib import Path",
        "import argparse",
        "import polars as pl",
        "",
        f"DEFAULT_INPUT = {source_default!r}",
        f"DEFAULT_OUTPUT = {output_default!r}",
        "",
        "def transform(lf: pl.LazyFrame) -> pl.LazyFrame:",
        '    """Apply the generated plan to a Polars LazyFrame."""',
    ]
    if not plan:
        lines.append("    # No changes were recommended by the profile; preserve the lazy input plan.")
    for step in plan:
        columns = step.columns
        if step.operation in {"drop_ids", "drop_high_missing", "drop_leakage"}:
            reason = {
                "drop_ids": "Identifier-like columns are commonly row keys, not reusable model features.",
                "drop_high_missing": "These columns have at least 50% missing values in the profile sample.",
                "drop_leakage": "These columns had a target predictive score of at least 0.80.",
            }[step.operation]
            lines.append(f"    # {reason} Review before removing business-critical identifiers.")
            lines.append(f"    lf = lf.drop({columns!r})")
        elif step.operation == "cast_numeric_text":
            lines.append("    # Strip currency/grouping/percent formatting before casting messy numeric text.")
            expressions = []
            for column in columns:
                # Float64 preserves decimal values that may appear in future batches,
                # even when the sampled values happened to be whole numbers.
                cast_type = "pl.Float64"
                expressions.append(
                    f"pl.col({column!r}).cast(pl.String).str.replace_all(r'[₹$€,%\\s]', '')"
                    f".str.replace_all(',', '').cast({cast_type}, strict=False).alias({column!r})"
                )
            lines.append(f"    lf = lf.with_columns([{', '.join(expressions)}])")
        elif step.operation == "normalize_text":
            lines.append("    # Strip surrounding whitespace from textual columns before category comparisons.")
            lines.append(
                "    lf = lf.with_columns(["
                + ", ".join(
                    f"pl.col({column!r}).cast(pl.String).str.strip_chars().alias({column!r})"
                    for column in columns
                )
                + "])"
            )
        elif step.operation == "drop_duplicates":
            lines.append("    # Match Pandas drop_duplicates: keep the first occurrence and preserve row order.")
            lines.append("    lf = lf.unique(maintain_order=True)")
        elif step.operation == "fill_nulls":
            expressions = [
                f"pl.col({column!r}).fill_null(pl.lit({_polars_literal(fill_values[column])}))"
                for column in columns if column in fill_values
            ]
            if expressions:
                lines.append("    # Fill nulls with deterministic sample-derived median/mode values.")
                lines.append(f"    lf = lf.with_columns([{', '.join(expressions)}])")
    lines.extend([
        "    return lf",
        "",
        "def scan_source(path):",
        "    suffix = Path(path).suffix.lower()",
        "    if suffix == '.csv':",
        "        return pl.scan_csv(path)",
        "    if suffix == '.parquet':",
        "        return pl.scan_parquet(path)",
        "    if suffix == '.json':",
        "        with Path(path).open('r', encoding='utf-8-sig') as source_file:",
        "            first_character = ''",
        "            while character := source_file.read(1):",
        "                if not character.isspace():",
        "                    first_character = character",
        "                    break",
        "        if first_character == '[':",
        "            return pl.read_json(path).lazy()",
        "        try:",
        "            return pl.scan_ndjson(path)",
        "        except Exception:",
        "            # Ordinary JSON arrays are not NDJSON; this fallback reads them eagerly.",
        "            return pl.read_json(path).lazy()",
        "    raise ValueError(f'Unsupported input file type: {suffix}')",
        "",
        "def main():",
        "    parser = argparse.ArgumentParser(description='Apply the generated SchemaGuard lazy cleaning plan.')",
        "    parser.add_argument('input', nargs='?', default=DEFAULT_INPUT, help='CSV, Parquet, or JSON Lines input file')",
        "    parser.add_argument('-o', '--output', default=DEFAULT_OUTPUT, help='Cleaned output file')",
        "    args = parser.parse_args()",
        "    if not args.input:",
        "        parser.error('provide an input path (this script was generated from an in-memory DataFrame)')",
        "    lf = transform(scan_source(args.input))",
        "    suffix = Path(args.output).suffix.lower()",
        "    if suffix == '.parquet':",
        "        # LazyFrame.sink_parquet streams the lazy plan directly to disk.",
        "        lf.sink_parquet(args.output)",
        "    elif suffix == '.csv':",
        "        lf.sink_csv(args.output)",
        "    elif suffix == '.json':",
        "        lf.sink_ndjson(args.output)",
        "    else:",
        "        raise ValueError(f'Unsupported output file type: {suffix}')",
        "    print(f'Wrote cleaned data to {args.output}')",
        "",
        "if __name__ == '__main__':",
        "    main()",
        "",
    ])
    return "\n".join(lines)


def clean(
    source: Any,
    target: str | None = None,
    engine: str = "pandas",
    output: str = "cleaned.csv",
    validate: bool = True,
) -> GeneratedCode:
    """Generate and optionally parity-validate a standalone cleaning script."""
    engine = engine.lower().strip()
    if engine not in {"pandas", "polars"}:
        raise ValueError("engine must be either 'pandas' or 'polars'")
    if not isinstance(output, (str, os.PathLike)):
        raise TypeError("output must be a string or path-like object")
    output_value = os.fspath(output)
    if not isinstance(output_value, str):
        raise TypeError("output path must resolve to text, not bytes")
    # Strip user-defined str subclasses before their representation is embedded
    # in the generated script's DEFAULT_OUTPUT assignment.
    output = str(output_value)
    report = analyze(source, target=target)
    sample = report.sample
    plan = create_plan(report)
    fill_values = _fill_values(sample, report, plan)
    source_default = Path(source).name if isinstance(source, str | os.PathLike) else None

    if engine == "pandas":
        code = _pandas_script(source_default, output, plan, fill_values)
    else:
        code = _polars_script(source_default, output, report, plan, fill_values)
        if validate and find_spec("polars") is None:
            raise ImportError(
                "Polars validation requires the optional dependency: pip install 'schemaguard-engine[fast]'"
            )

    validation: dict[str, Any] = {"enabled": bool(validate), "passed": None}
    if validate:
        # Compile without executing in the caller, then exercise the generated
        # script's transform in a dedicated child process.
        compile(code, "<schemaguard-generated>", "exec")
        reference = _apply_plan_pandas(sample, plan, fill_values)
        actual = _execute_generated_transform(code, sample, engine)
        if list(actual.columns) != list(reference.columns) or actual.shape != reference.shape:
            raise RuntimeError(
                "Generated cleaning script failed parity validation: "
                f"generated shape={actual.shape}, reference shape={reference.shape}; "
                f"generated columns={list(actual.columns)!r}, reference columns={list(reference.columns)!r}"
            )
        _assert_value_parity(actual, reference)
        validation.update({
            "passed": True,
            "validation_level": "sample_value_parity",
            "sample_rows_before": int(len(sample)),
            "sample_rows_after": int(len(actual)),
            "sample_columns_before": int(len(sample.columns)),
            "sample_columns_after": int(len(actual.columns)),
            "reference_engine": "pandas",
        })

    return GeneratedCode(code=code, engine=engine, plan=plan, validation=validation)
