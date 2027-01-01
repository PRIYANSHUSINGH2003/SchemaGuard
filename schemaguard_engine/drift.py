"""Schema and population-distribution drift comparison."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from schemaguard_engine.profiler import ProfileReport, analyze


@dataclass(slots=True)
class DriftReport:
    """Summary of structural, null-rate, and population distribution changes."""

    added_columns: list[str] = field(default_factory=list)
    removed_columns: list[str] = field(default_factory=list)
    type_changes: dict[str, dict[str, str]] = field(default_factory=dict)
    null_rate_changes: dict[str, dict[str, float]] = field(default_factory=dict)
    psi: dict[str, float] = field(default_factory=dict)
    psi_status: dict[str, str] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    @property
    def has_drift(self) -> bool:
        return bool(
            self.added_columns
            or self.removed_columns
            or self.type_changes
            or any(item["delta_percentage_points"] >= 5.0 for item in self.null_rate_changes.values())
            or any(value >= 0.10 for value in self.psi.values())
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "added_columns": self.added_columns,
            "removed_columns": self.removed_columns,
            "type_changes": self.type_changes,
            "null_rate_changes": self.null_rate_changes,
            "psi": self.psi,
            "psi_status": self.psi_status,
            "warnings": self.warnings,
            "has_drift": self.has_drift,
        }


def _as_report(value: Any) -> ProfileReport:
    if isinstance(value, ProfileReport):
        return value
    return analyze(value, n=20_000, random_state=42)


def _psi_numeric(reference: pd.Series, current: pd.Series) -> float:
    ref = pd.to_numeric(reference, errors="coerce").dropna().astype(float)
    cur = pd.to_numeric(current, errors="coerce").dropna().astype(float)
    if ref.empty and cur.empty:
        return 0.0
    if ref.empty or cur.empty:
        return _psi_categorical(reference, current)
    if ref.nunique() <= 10:
        return _psi_categorical(reference, current)
    quantiles = np.unique(ref.quantile(np.linspace(0, 1, 11)).to_numpy(dtype=float))
    if len(quantiles) <= 1:
        return 0.0
    edges = np.concatenate(([-np.inf], quantiles[1:-1], [np.inf]))
    expected, _ = np.histogram(ref, bins=edges)
    actual, _ = np.histogram(cur, bins=edges)
    return _psi_from_counts(expected.astype(float), actual.astype(float))


def _psi_categorical(reference: pd.Series, current: pd.Series) -> float:
    ref = reference.astype("string")
    cur = current.astype("string")
    observed = set(ref.dropna().unique()) | set(cur.dropna().unique())
    null_token = "<SCHEMAGUARD_NULL>"
    while null_token in observed:
        null_token += "_"
    ref = ref.fillna(null_token)
    cur = cur.fillna(null_token)
    categories = sorted(set(ref.unique()) | set(cur.unique()))
    expected = ref.value_counts().reindex(categories, fill_value=0).to_numpy(dtype=float)
    actual = cur.value_counts().reindex(categories, fill_value=0).to_numpy(dtype=float)
    return _psi_from_counts(expected, actual)


def _psi_from_counts(expected: np.ndarray, actual: np.ndarray) -> float:
    if expected.size == 0:
        return 0.0
    epsilon = 1e-6
    expected_pct = (expected + epsilon) / (expected.sum() + epsilon * len(expected))
    actual_pct = (actual + epsilon) / (actual.sum() + epsilon * len(actual))
    value = float(np.sum((actual_pct - expected_pct) * np.log(actual_pct / expected_pct)))
    return max(value, 0.0)


def _psi_status(value: float) -> str:
    if value < 0.10:
        return "stable"
    if value < 0.25:
        return "moderate"
    return "major"


def compare(reference: Any, current: Any) -> DriftReport:
    """Compare two sources for schema and distribution drift.

    PSI interpretation: below 0.10 is stable, 0.10–0.25 is moderate, and
    0.25 or above is major drift. Statistics are computed over deterministic
    samples; source row counts remain exact in each ProfileReport.
    """
    reference_report = _as_report(reference)
    current_report = _as_report(current)
    ref_sample = reference_report.sample
    cur_sample = current_report.sample
    ref_columns = set(reference_report.columns)
    cur_columns = set(current_report.columns)

    added = sorted(cur_columns - ref_columns)
    removed = sorted(ref_columns - cur_columns)
    type_changes: dict[str, dict[str, str]] = {}
    null_changes: dict[str, dict[str, float]] = {}
    psi_values: dict[str, float] = {}
    psi_status: dict[str, str] = {}
    warnings: list[str] = []

    if added:
        warnings.append("Added columns detected: " + ", ".join(added))
    if removed:
        warnings.append("Removed columns detected: " + ", ".join(removed))

    for name in sorted(ref_columns & cur_columns):
        ref_info = reference_report.columns[name]
        cur_info = current_report.columns[name]
        ref_type = str(ref_info.get("semantic_type", "unknown"))
        cur_type = str(cur_info.get("semantic_type", "unknown"))
        if ref_type != cur_type:
            type_changes[name] = {"reference": ref_type, "current": cur_type}
            warnings.append(f"Type change in {name!r}: {ref_type} -> {cur_type}.")

        ref_null = float(ref_info.get("null_percentage", 0.0))
        cur_null = float(cur_info.get("null_percentage", 0.0))
        delta = cur_null - ref_null
        null_changes[name] = {
            "reference_percentage": ref_null,
            "current_percentage": cur_null,
            "delta_percentage_points": delta,
        }
        if delta >= 5.0:
            warnings.append(f"Null-rate spike in {name!r}: +{delta:.2f} percentage points.")

        if name not in ref_sample.columns or name not in cur_sample.columns:
            continue
        if ref_type == "id" or cur_type == "id":
            warnings.append(f"Skipped population PSI for identifier-like column {name!r}.")
            continue
        if ref_type in {"integer", "float"} and cur_type in {"integer", "float"}:
            value = _psi_numeric(ref_sample[name], cur_sample[name])
        else:
            value = _psi_categorical(ref_sample[name], cur_sample[name])
        status = _psi_status(value)
        psi_values[name] = value
        psi_status[name] = status
        if status != "stable":
            warnings.append(f"{status.capitalize()} distribution drift in {name!r} (PSI={value:.3f}).")

    return DriftReport(
        added_columns=added,
        removed_columns=removed,
        type_changes=type_changes,
        null_rate_changes=null_changes,
        psi=psi_values,
        psi_status=psi_status,
        warnings=warnings,
    )
