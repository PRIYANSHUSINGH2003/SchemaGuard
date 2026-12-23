"""Generate standalone pandas or Polars cleaning scripts from profile evidence."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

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
    if isinstance(value, np.generic):
        value = value.item()
    if value is pd.NA or value is None:
        return "None"
    if isinstance(value, pd.Timestamp):
        return f"pd.Timestamp({value.isoformat()!r})"
    if isinstance(value, float) and not np.isfinite(value):
        return "None"
    return repr(value)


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
            normalized = series.dropna().map(
                lambda value: value.strip() if isinstance(value, str) else value
            )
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
                if pd.api.types.is_object_dtype(df[column].dtype) or pd.api.types.is_string_dtype(
                    df[column].dtype
                ):
                    df[column] = df[column].map(
                        lambda value: value.strip() if isinstance(value, str) else value
                    )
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
        lines.append(
            "    # No changes were recommended by the profile; preserve the input rows and columns."
        )
    for step in plan:
        columns = step.columns
        if step.operation in {"drop_ids", "drop_high_missing", "drop_leakage"}:
            reason = {
                "drop_ids": "Identifier-like columns can act as row keys rather than generalizable features.",
                "drop_high_missing": "These columns have at least 50% missing values in the profile sample.",
                "drop_leakage": "These columns showed unusually strong single-feature target predictiveness.",
            }[step.operation]
            lines.append(
                f"    # {reason} Review this decision if these columns are required downstream."
            )
            lines.append(f"    df = df.drop(columns={columns!r}, errors='ignore')")
        elif step.operation == "cast_numeric_text":
            lines.append(
                "    # Normalize currency marks, grouping commas, percent signs, and spaces before numeric parsing."
            )
            for column in columns:
                lines.append(
                    f"    if {column!r} in df.columns:"
                    f"\n        cleaned = df[{column!r}].astype('string').str.replace(r'[₹$€,%\\s]', '', regex=True)"
                    f"\n        cleaned = cleaned.str.replace(',', '', regex=False).str.strip()"
                    f"\n        df[{column!r}] = pd.to_numeric(cleaned, errors='coerce')"
                )
        elif step.operation == "normalize_text":
            lines.append(
                "    # Trim accidental surrounding whitespace without changing non-string values."
            )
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
            lines.append(
                "    # Fill remaining nulls using sample-derived median/mode values to keep behavior reproducible."
            )
            for column in columns:
                if column in fill_values:
                    lines.append(
                        f"    if {column!r} in df.columns:\n"
                        f"        df[{column!r}] = df[{column!r}].fillna({_python_literal(fill_values[column])})"
                    )
    lines.extend(
        [
            "    return df",
            "",
            "def read_source(path):",
            "    suffix = Path(path).suffix.lower()",
            "    if suffix == '.csv':",
            "        return pd.read_csv(path)",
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
        ]
    )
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
        lines.append(
            "    # No changes were recommended by the profile; preserve the lazy input plan."
        )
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
            lines.append(
                "    # Strip currency/grouping/percent formatting before casting messy numeric text."
            )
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
            lines.append(
                "    # Strip surrounding whitespace from textual columns before category comparisons."
            )
            lines.append(
                "    lf = lf.with_columns(["
                + ", ".join(
                    f"pl.col({column!r}).cast(pl.String).str.strip_chars().alias({column!r})"
                    for column in columns
                )
                + "])"
            )
        elif step.operation == "drop_duplicates":
            lines.append(
                "    # Remove duplicate rows without requiring order preservation, keeping streaming execution available."
            )
            lines.append("    lf = lf.unique(maintain_order=False)")
        elif step.operation == "fill_nulls":
            expressions = [
                f"pl.col({column!r}).fill_null(pl.lit({_python_literal(fill_values[column])}))"
                for column in columns
                if column in fill_values
            ]
            if expressions:
                lines.append(
                    "    # Fill nulls with deterministic sample-derived median/mode values."
                )
                lines.append(f"    lf = lf.with_columns([{', '.join(expressions)}])")
    lines.extend(
        [
            "    return lf",
            "",
            "def scan_source(path):",
            "    suffix = Path(path).suffix.lower()",
            "    if suffix == '.csv':",
            "        return pl.scan_csv(path)",
            "    if suffix == '.parquet':",
            "        return pl.scan_parquet(path)",
            "    if suffix == '.json':",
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
        ]
    )
    return "\n".join(lines)


def clean(
    source: Any,
    target: str | None = None,
    engine: str = "pandas",
    output: str = "cleaned.parquet",
    validate: bool = True,
) -> GeneratedCode:
    """Generate and optionally parity-validate a standalone cleaning script."""
    engine = engine.lower().strip()
    if engine not in {"pandas", "polars"}:
        raise ValueError("engine must be either 'pandas' or 'polars'")
    report = analyze(source, target=target)
    sample = report.sample
    plan = create_plan(report)
    fill_values = _fill_values(sample, report, plan)
    source_default = (
        str(Path(source).expanduser().resolve()) if isinstance(source, str | os.PathLike) else None
    )

    pl = None
    if engine == "pandas":
        code = _pandas_script(source_default, output, plan, fill_values)
    else:
        code = _polars_script(source_default, output, report, plan, fill_values)
        if validate:
            try:
                import polars as pl
            except ImportError as exc:
                raise ImportError(
                    "Polars validation requires the optional dependency: pip install 'schemaguard-engine[fast]'"
                ) from exc

    validation: dict[str, Any] = {"enabled": bool(validate), "passed": None}
    if validate:
        reference = _apply_plan_pandas(sample, plan, fill_values)
        namespace: dict[str, Any] = {"__name__": "_schemaguard_generated_validation"}
        exec(compile(code, "<schemaguard-generated>", "exec"), namespace)  # noqa: S102
        if engine == "pandas":
            actual = namespace["transform"](sample.copy())
        else:
            # Convert pandas missing values (NaN, pd.NA, NaT) into Python None.
            # Polars uses None to represent null values.
            polars_compatible_sample = sample.astype(object).where(
                sample.notna(),
                None,
            )

            polars_frame = pl.DataFrame(polars_compatible_sample.to_dict(orient="list"))
            lazy_result = namespace["transform"](polars_frame.lazy())
            result_frame = lazy_result.collect(engine="streaming")
            actual = pd.DataFrame(result_frame.to_dict(as_series=False))
        if list(actual.columns) != list(reference.columns) or actual.shape != reference.shape:
            raise RuntimeError(
                "Generated cleaning script failed parity validation: "
                f"generated shape={actual.shape}, reference shape={reference.shape}; "
                f"generated columns={list(actual.columns)!r}, reference columns={list(reference.columns)!r}"
            )
        validation.update(
            {
                "passed": True,
                "sample_rows_before": int(len(sample)),
                "sample_rows_after": int(len(actual)),
                "sample_columns_before": int(len(sample.columns)),
                "sample_columns_after": int(len(actual.columns)),
                "reference_engine": "pandas",
            }
        )

    return GeneratedCode(code=code, engine=engine, plan=plan, validation=validation)
