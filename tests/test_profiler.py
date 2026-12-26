from __future__ import annotations

import pandas as pd
import pytest

from schemaguard_engine.profiler import analyze


def test_detects_currency_and_messy_numeric_text() -> None:
    frame = pd.DataFrame(
        {
            "revenue": ["₹1,25,000", "$99.50", "€ 2,000", "1,000", None],
            "category": ["north", "south", "north", "west", "south"],
        }
    )

    report = analyze(frame)

    assert report.columns["revenue"]["numeric_text"] is True
    assert report.columns["revenue"]["semantic_type"] in {"integer", "float"}
    assert report.columns["revenue"]["null_count"] == 1
    assert report.overview["row_count"] == 5
    assert report.to_dict()["columns"]["revenue"]["numeric_text"] is True
    assert '"overview"' in report.to_json()


def test_flags_email_phone_ip_and_luhn_valid_card_columns() -> None:
    frame = pd.DataFrame(
        {
            "email": ["alex@example.com", "not-an-email"],
            "phone": ["+91 98765 43210", "unknown"],
            "ip_address": ["192.168.1.20", "localhost"],
            "card_number": ["4532015112830366", "not-a-card"],
        }
    )

    report = analyze(frame)

    assert report.columns["email"]["pii"] == ["email address"]
    assert report.columns["phone"]["pii"] == ["phone number"]
    assert report.columns["ip_address"]["pii"] == ["IP address"]
    assert report.columns["card_number"]["pii"] == ["payment-card number (Luhn-valid)"]
    assert len([warning for warning in report.warnings if "Potential PII" in warning]) == 4


def test_warns_when_single_feature_predicts_target() -> None:
    target = [0, 1] * 50
    frame = pd.DataFrame(
        {
            "target": target,
            "target_copy": target,
            "noise": [index % 7 for index in range(len(target))],
        }
    )

    report = analyze(frame, target="target")

    assert report.columns["target_copy"]["target_predictive_score"] >= 0.80
    assert any("Likely target leakage" in warning and "target_copy" in warning for warning in report.warnings)


def test_rejects_arbitrary_object_values_before_string_conversion(tmp_path) -> None:
    from pathlib import Path

    class UntrustedValue:
        def __init__(self, marker: str) -> None:
            self.marker = marker

        def __str__(self) -> str:
            Path(self.marker).write_text("called", encoding="utf-8")
            return "looks harmless"

        def __repr__(self) -> str:
            return "<UntrustedValue>"

    marker = tmp_path / "object-stringified.txt"
    frame = pd.DataFrame({"payload": [UntrustedValue(str(marker)), None]})

    import pytest

    with pytest.raises(TypeError, match="Unsupported object value"):
        analyze(frame)

    assert not marker.exists()


def test_analyze_rejects_duplicate_or_non_string_column_names() -> None:
    import pytest

    duplicate = pd.DataFrame([[1, 2]], columns=["value", "value"])
    with pytest.raises(ValueError, match="column names must be unique"):
        analyze(duplicate)

    non_string = pd.DataFrame([[1]], columns=[1])
    with pytest.raises(TypeError, match="column names must be strings"):
        analyze(non_string)


def test_rejects_arbitrary_objects_in_categorical_columns_before_string_conversion(tmp_path) -> None:
    from pathlib import Path

    import pytest

    class UntrustedCategory:
        def __init__(self, marker: str) -> None:
            self.marker = marker

        def __str__(self) -> str:
            Path(self.marker).write_text("called", encoding="utf-8")
            return "category"

    marker = tmp_path / "categorical-stringified.txt"
    value = UntrustedCategory(str(marker))
    frame = pd.DataFrame({"payload": pd.Categorical([value, None])})

    with pytest.raises(TypeError, match="Unsupported object value"):
        analyze(frame)

    assert not marker.exists()


def test_rejects_complex_numeric_columns() -> None:
    frame = pd.DataFrame({"measurement": [1 + 2j, 2 + 3j]})

    with pytest.raises(TypeError, match="Complex-valued column"):
        analyze(frame)
