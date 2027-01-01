"""Deterministic schema, PII, numeric-text, and target-leakage profiling."""

from __future__ import annotations

import ipaddress
import json
import math
import re
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

import numpy as np
import pandas as pd

from schemaguard_engine.sampler import sample_source

_EMAIL_RE = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
_PHONE_RE = re.compile(r"(?<!\w)(?:\+?\d[\d\s().-]{8,}\d)(?!\w)")
_IP_RE = re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])")
_IPV6_RE = re.compile(r"(?i)(?<![\w:])(?:[0-9a-f]{0,4}:){2,}[0-9a-f:]{0,4}(?![\w:])")
_CURRENCY_RE = re.compile(r"[₹$€,%\s]")
_MIN_CATEGORY_OBSERVATIONS = 5

_SAFE_OBJECT_SCALAR_TYPES = {
    str,
    int,
    float,
    bool,
    bytes,
    date,
    datetime,
    time,
    timedelta,
    Decimal,
    UUID,
    pd.Timestamp,
    pd.Timedelta,
}
_SAFE_NUMPY_SCALAR_TYPES = {
    np.bool_,
    np.byte,
    np.ubyte,
    np.short,
    np.ushort,
    np.intc,
    np.uintc,
    np.int_,
    np.uint,
    np.longlong,
    np.ulonglong,
    np.half,
    np.single,
    np.double,
    np.longdouble,
    np.str_,
    np.bytes_,
    np.datetime64,
    np.timedelta64,
}


def _validate_profile_frame(frame: pd.DataFrame) -> None:
    """Reject ambiguous schemas and arbitrary Python objects before profiling.

    Profiling operations stringify and hash object-column values. Calling those
    protocols on arbitrary instances can execute user-defined methods. Tabular
    inputs therefore use unique string column names and inert scalar values.
    """
    if not frame.columns.is_unique:
        raise ValueError("DataFrame column names must be unique")
    invalid_names = [name for name in frame.columns if type(name) is not str]
    if invalid_names:
        raise TypeError("DataFrame column names must be strings")

    for name in frame.columns:
        series = frame[name]
        if pd.api.types.is_complex_dtype(series.dtype):
            raise TypeError(f"Complex-valued column {name!r} is not supported for profiling")
        if pd.api.types.is_object_dtype(series.dtype):
            values = series.array
        elif isinstance(series.dtype, pd.CategoricalDtype):
            # Categorical arrays can also carry arbitrary Python instances.
            values = series.cat.categories
        else:
            continue
        for position, value in enumerate(values):
            if value is None or value is pd.NA or value is pd.NaT:
                continue
            value_type = type(value)
            if value_type in _SAFE_OBJECT_SCALAR_TYPES or value_type in _SAFE_NUMPY_SCALAR_TYPES:
                continue
            raise TypeError(
                f"Unsupported object value in column {name!r} at sampled position {position}: "
                f"{value_type.__name__}. Convert object values to supported scalar types "
                "before profiling."
            )


def _clean_numeric_text(values: pd.Series) -> pd.Series:
    cleaned = values.astype("string").str.replace(_CURRENCY_RE, "", regex=True)
    cleaned = cleaned.str.replace(",", "", regex=False).str.strip()
    return pd.to_numeric(cleaned, errors="coerce")


def _luhn_valid(value: str) -> bool:
    digits = re.sub(r"\D", "", value)
    if not 13 <= len(digits) <= 19:
        return False
    total = 0
    parity = len(digits) % 2
    for index, char in enumerate(digits):
        number = int(char)
        if index % 2 == parity:
            number *= 2
            if number > 9:
                number -= 9
        total += number
    return total % 10 == 0


def _pii_kinds(series: pd.Series, semantic_type: str, column_name: str) -> list[str]:
    kinds: set[str] = set()
    non_null = series.dropna()
    normalized_name = re.sub(r"[^a-z0-9]+", "_", column_name.lower()).strip("_")
    named_phone = any(
        token in {"phone", "mobile", "telephone", "tel"}
        for token in normalized_name.split("_")
    )
    allow_phone_detection = semantic_type not in {"integer", "float", "datetime"} or named_phone
    for raw in non_null.head(10_000).astype(str):
        value = raw.strip()
        if not value:
            continue
        if _EMAIL_RE.search(value):
            kinds.add("email address")
        ip_candidates = _IP_RE.findall(value) + _IPV6_RE.findall(value)
        for candidate in ip_candidates:
            try:
                ipaddress.ip_address(candidate)
            except ValueError:
                continue
            kinds.add("IP address")
            break
        if semantic_type != "datetime" and _luhn_valid(value):
            kinds.add("payment-card number (Luhn-valid)")
        elif allow_phone_detection and _PHONE_RE.search(value):
            digits = re.sub(r"\D", "", value)
            # Exclude short identifiers and unusually long digit strings.
            if 10 <= len(digits) <= 15:
                kinds.add("phone number")
    return sorted(kinds)


def _is_datetime_like(series: pd.Series) -> bool:
    if pd.api.types.is_datetime64_any_dtype(series.dtype):
        return True
    if not (pd.api.types.is_object_dtype(series.dtype) or pd.api.types.is_string_dtype(series.dtype)):
        return False
    values = series.dropna()
    if values.empty:
        return False
    sample = values.astype(str).head(1_000)
    # Requiring common date separators avoids interpreting ordinary integers as dates.
    date_like = sample.str.contains(r"[-/:T]", regex=True).mean()
    if date_like < 0.6:
        return False
    parsed = pd.to_datetime(sample, errors="coerce", format="mixed", utc=False)
    return float(parsed.notna().mean()) >= 0.85


def _semantic_type(name: str, series: pd.Series) -> tuple[str, bool, pd.Series | None]:
    non_null = series.dropna()
    cardinality = int(non_null.nunique(dropna=True))
    name_normalized = re.sub(r"[^a-z0-9]+", "_", str(name).lower()).strip("_")
    uniqueness = cardinality / max(len(non_null), 1)

    if name_normalized in {"id", "uuid", "guid", "key"} or name_normalized.endswith(("_id", "_uuid", "_key")):
        return "id", False, None
    if pd.api.types.is_bool_dtype(series.dtype):
        return "boolean", False, None
    if pd.api.types.is_datetime64_any_dtype(series.dtype) or _is_datetime_like(series):
        return "datetime", False, None
    if pd.api.types.is_integer_dtype(series.dtype):
        return "integer", False, pd.to_numeric(series, errors="coerce")
    if pd.api.types.is_numeric_dtype(series.dtype):
        if uniqueness >= 0.995 and len(non_null) >= 30 and "id" in name_normalized:
            return "id", False, None
        return "float", False, pd.to_numeric(series, errors="coerce")

    if not non_null.empty:
        parsed = _clean_numeric_text(non_null)
        parse_rate = float(parsed.notna().mean())
        if parse_rate >= 0.95:
            numeric = _clean_numeric_text(series)
            finite = numeric.dropna()
            semantic = "integer" if finite.empty or np.allclose(finite, np.round(finite)) else "float"
            return semantic, True, numeric

    if uniqueness >= 0.995 and len(non_null) >= 30 and ("id" in name_normalized or "uuid" in name_normalized):
        return "id", False, None

    avg_length = float(non_null.astype(str).str.len().mean()) if not non_null.empty else 0.0
    category_limit = max(20, int(math.sqrt(max(len(non_null), 1)) * 2))
    if cardinality <= category_limit and avg_length <= 80:
        return "categorical", False, None
    return "free_text", False, None


def _predictive_score(feature: pd.Series, target: pd.Series) -> float | None:
    aligned = pd.DataFrame({"feature": feature, "target": target}).dropna()
    if len(aligned) < 8:
        return None
    y = aligned["target"]
    if y.nunique() < 2:
        return None

    binary_target = y.nunique() == 2
    if binary_target:
        y_numeric = y.astype("category").cat.codes.astype(float).to_numpy()
        baseline_probability = float(y_numeric.mean())
        baseline_loss = float(np.mean((y_numeric - baseline_probability) ** 2))
        if baseline_loss <= 0:
            return None
        x = aligned["feature"]
        if pd.api.types.is_numeric_dtype(x.dtype):
            x_num = pd.to_numeric(x, errors="coerce")
            bins = pd.qcut(x_num.rank(method="first"), q=min(10, x_num.nunique()), duplicates="drop")
            groups = pd.Series(y_numeric, index=aligned.index).groupby(bins, observed=False).mean()
            predictions = pd.Series(bins, index=aligned.index).map(groups).astype(float).to_numpy()
        else:
            codes = x.astype(str)
            grouped = pd.DataFrame({"category": codes.to_numpy(), "target": y_numeric})
            statistics = grouped.groupby("category")["target"].agg(["mean", "size"])
            supported_means = statistics.loc[
                statistics["size"] >= _MIN_CATEGORY_OBSERVATIONS, "mean"
            ]
            predictions = codes.map(supported_means).fillna(baseline_probability).to_numpy(dtype=float)
        model_loss = float(np.mean((y_numeric - predictions) ** 2))
        return float(np.clip(1.0 - model_loss / baseline_loss, -1.0, 1.0))

    y_numeric_series = pd.to_numeric(y, errors="coerce")
    if y_numeric_series.notna().mean() < 0.95:
        target_codes = y.astype("category").cat.codes.to_numpy()
        class_count = int(y.nunique())
        one_hot = np.eye(class_count, dtype=float)[target_codes]
        baseline_probabilities = one_hot.mean(axis=0)
        baseline_loss = float(np.mean(np.sum((one_hot - baseline_probabilities) ** 2, axis=1)))
        if baseline_loss <= 0:
            return None

        x = aligned["feature"]
        if pd.api.types.is_numeric_dtype(x.dtype):
            unique_values = int(x.nunique())
            if unique_values <= 1:
                group_keys = pd.Series("all", index=aligned.index)
            else:
                bins = pd.qcut(
                    pd.to_numeric(x, errors="coerce").rank(method="first"),
                    q=min(10, unique_values),
                    duplicates="drop",
                )
                group_keys = pd.Series(bins.astype(str), index=aligned.index)
        else:
            group_keys = x.astype(str)

        class_columns = [f"class_{index}" for index in range(class_count)]
        grouped = pd.DataFrame(one_hot, columns=class_columns)
        grouped["group"] = group_keys.to_numpy()
        group_sizes = grouped.groupby("group", sort=False).size()
        group_means = grouped.groupby("group", sort=False)[class_columns].mean()
        supported_means = group_means.loc[
            group_sizes >= _MIN_CATEGORY_OBSERVATIONS
        ]
        predictions = np.tile(baseline_probabilities, (len(y), 1))
        for class_index, column in enumerate(class_columns):
            predictions[:, class_index] = (
                group_keys.map(supported_means[column])
                .fillna(baseline_probabilities[class_index])
                .to_numpy(dtype=float)
            )
        model_loss = float(np.mean(np.sum((one_hot - predictions) ** 2, axis=1)))
        return float(np.clip(1.0 - model_loss / baseline_loss, -1.0, 1.0))
    y_numeric = y_numeric_series.to_numpy(dtype=float)
    total = float(np.sum((y_numeric - np.mean(y_numeric)) ** 2))
    if total <= 0:
        return None
    x = aligned["feature"]
    if pd.api.types.is_numeric_dtype(x.dtype):
        x_numeric = pd.to_numeric(x, errors="coerce").to_numpy(dtype=float)
        if np.std(x_numeric) == 0:
            return 0.0
        correlation = float(np.corrcoef(x_numeric, y_numeric)[0, 1])
        return float(np.clip(correlation * correlation, 0.0, 1.0))
    categories = x.astype(str)
    grouped = pd.DataFrame({"category": categories.to_numpy(), "target": y_numeric})
    statistics = grouped.groupby("category")["target"].agg(["mean", "size"])
    supported_means = statistics.loc[
        statistics["size"] >= _MIN_CATEGORY_OBSERVATIONS, "mean"
    ]
    predictions = categories.map(supported_means).fillna(float(np.mean(y_numeric))).to_numpy(dtype=float)
    return float(np.clip(1.0 - np.sum((y_numeric - predictions) ** 2) / total, -1.0, 1.0))


@dataclass(slots=True)
class ProfileReport:
    """Structured profiling result for a sampled data source."""

    overview: dict[str, Any]
    columns: dict[str, dict[str, Any]]
    warnings: list[str] = field(default_factory=list)
    target: str | None = None
    _sample: pd.DataFrame = field(default_factory=pd.DataFrame, repr=False, compare=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            "overview": self.overview,
            "columns": self.columns,
            "warnings": list(self.warnings),
            "target": self.target,
        }

    def to_json(self, *, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, default=_json_default, allow_nan=False)

    def contract(self):
        """Build a DataContract from the profiled sample."""
        from schemaguard_engine.contract import DataContract

        return DataContract.from_report(self)

    @property
    def sample(self) -> pd.DataFrame:
        """Return a defensive copy of the sample used for this report."""
        return self._sample.copy()


def _json_default(value: Any) -> Any:
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.floating):
        return float(value)
    if isinstance(value, np.bool_):
        return bool(value)
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if pd.isna(value):
        return None
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def analyze(
    source: Any,
    target: str | None = None,
    n: int = 5000,
    random_state: int = 42,
) -> ProfileReport:
    """Profile source data for schema, quality, PII, and target leakage.

    The row count is exact for supported sources; column statistics are computed
    from the deterministic sample returned by :func:`sample_source`.
    """
    sample, true_row_count = sample_source(source, n=n, random_state=random_state)
    _validate_profile_frame(sample)
    if target is not None and target not in sample.columns:
        raise ValueError(f"target column {target!r} was not found in the sampled data")

    duplicate_pct = float(sample.duplicated().mean() * 100) if len(sample) else 0.0
    sampled_memory = int(sample.memory_usage(index=True, deep=True).sum())
    estimated_memory = (
        int(round(sampled_memory * true_row_count / len(sample))) if len(sample) else sampled_memory
    )
    overview: dict[str, Any] = {
        "row_count": int(true_row_count),
        "sampled_rows": int(len(sample)),
        "column_count": int(len(sample.columns)),
        "estimated_memory_bytes": estimated_memory,
        "sample_memory_bytes": sampled_memory,
        "duplicate_row_percentage": duplicate_pct,
    }

    columns: dict[str, dict[str, Any]] = {}
    warnings: list[str] = []
    for column_name in sample.columns:
        series = sample[column_name]
        semantic_type, numeric_text, numeric_values = _semantic_type(str(column_name), series)
        null_count = int(series.isna().sum())
        null_pct = float(series.isna().mean() * 100) if len(series) else 0.0
        distinct = int(series.nunique(dropna=True))
        analysis_values = numeric_values if numeric_values is not None else (
            pd.to_numeric(series, errors="coerce") if pd.api.types.is_numeric_dtype(series.dtype) else None
        )
        skewness: float | None = None
        outlier_pct: float | None = None
        if analysis_values is not None:
            values = analysis_values.dropna().astype(float)
            if len(values) >= 3:
                skew = float(values.skew())
                skewness = skew if math.isfinite(skew) else None
            if len(values) >= 4:
                q1, q3 = values.quantile([0.25, 0.75])
                iqr = float(q3 - q1)
                if iqr == 0:
                    outlier_pct = float((values != q1).mean() * 100)
                else:
                    lower, upper = float(q1 - 1.5 * iqr), float(q3 + 1.5 * iqr)
                    outlier_pct = float(((values < lower) | (values > upper)).mean() * 100)

        column_info: dict[str, Any] = {
            "semantic_type": semantic_type,
            "dtype": str(series.dtype),
            "null_count": null_count,
            "null_percentage": null_pct,
            "cardinality": distinct,
            "skewness": skewness,
            "iqr_outlier_percentage": outlier_pct,
            "numeric_text": numeric_text,
        }
        pii_kinds = _pii_kinds(series, semantic_type, str(column_name))
        if pii_kinds:
            column_info["pii"] = pii_kinds
            warnings.append(
                f"Potential PII detected in column {column_name!r}: {', '.join(pii_kinds)}. "
                "Review access controls and avoid exposing raw values."
            )
        columns[str(column_name)] = column_info

    if duplicate_pct > 0:
        warnings.append(f"{duplicate_pct:.2f}% of sampled rows are duplicates.")

    if target is not None:
        target_values = sample[target]
        for feature_name in sample.columns:
            if feature_name == target:
                continue
            score = _predictive_score(sample[feature_name], target_values)
            if score is not None:
                columns[str(feature_name)]["target_predictive_score"] = score
                columns[str(feature_name)]["target_score_metric"] = (
                    "brier_skill"
                    if target_values.nunique(dropna=True) == 2
                    or pd.to_numeric(target_values.dropna(), errors="coerce").notna().mean() < 0.95
                    else "r2"
                )
                if score >= 0.80:
                    warnings.append(
                        f"Likely target leakage: column {feature_name!r} has single-feature "
                        f"predictive score {score:.3f} (>= 0.80) against target {target!r}."
                    )

    return ProfileReport(
        overview=overview,
        columns=columns,
        warnings=warnings,
        target=target,
        _sample=sample.copy(),
    )
