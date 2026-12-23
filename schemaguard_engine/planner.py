"""Engine-neutral cleaning plan generation."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class PlanStep:
    operation: str
    columns: list[str]
    risk: str
    confidence: float
    reason: str
    params: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def create_plan(report: Any) -> list[PlanStep]:
    """Convert profile evidence into a conservative, ordered cleaning plan."""
    columns = report.columns
    target = report.target
    steps: list[PlanStep] = []

    ids = [
        name
        for name, info in columns.items()
        if info.get("semantic_type") == "id" and name != target
    ]
    if ids:
        steps.append(
            PlanStep(
                "drop_ids",
                ids,
                "high",
                0.88,
                "Identifier-like columns are usually row keys rather than model features; verify before removal.",
            )
        )

    leakage = [
        name
        for name, info in columns.items()
        if name != target and info.get("target_predictive_score", 0.0) >= 0.80
    ]
    if leakage:
        steps.append(
            PlanStep(
                "drop_leakage",
                leakage,
                "high",
                0.92,
                "A single feature explains at least 80% of target baseline loss/variance and may encode the outcome.",
            )
        )

    high_missing = [
        name
        for name, info in columns.items()
        if name != target and info.get("null_percentage", 0.0) >= 50.0
    ]
    if high_missing:
        steps.append(
            PlanStep(
                "drop_high_missing",
                high_missing,
                "high",
                0.90,
                "At least half of sampled values are missing; dropping is safer than inventing substantial data.",
            )
        )

    numeric_text = [
        name for name, info in columns.items() if name != target and info.get("numeric_text")
    ]
    if numeric_text:
        steps.append(
            PlanStep(
                "cast_numeric_text",
                numeric_text,
                "medium",
                0.97,
                "At least 95% of non-null text values parse as numbers after normalizing currency and separators.",
            )
        )

    text_columns = [
        name
        for name, info in columns.items()
        if name != target and info.get("semantic_type") in {"categorical", "free_text"}
    ]
    if text_columns:
        steps.append(
            PlanStep(
                "normalize_text",
                text_columns,
                "low",
                0.95,
                "Trim leading and trailing whitespace to reduce accidental category duplication.",
            )
        )

    null_columns = [
        name
        for name, info in columns.items()
        if name != target and info.get("null_percentage", 0.0) > 0 and name not in high_missing
    ]
    if null_columns:
        steps.append(
            PlanStep(
                "fill_nulls",
                null_columns,
                "medium",
                0.86,
                "Fill remaining missing values with sample-derived median (numeric) or mode (categorical).",
            )
        )

    duplicate_pct = float(report.overview.get("duplicate_row_percentage", 0.0))
    if duplicate_pct > 0:
        steps.append(
            PlanStep(
                "drop_duplicates",
                list(columns),
                "medium",
                0.98,
                f"The sample contains {duplicate_pct:.2f}% duplicate rows; run this after normalization and null filling.",
            )
        )

    return steps


# Short alias for callers that prefer planner.plan(report).
plan = create_plan
