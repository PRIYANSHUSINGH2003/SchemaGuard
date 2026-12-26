from __future__ import annotations

import pandas as pd
from typer.testing import CliRunner

from schemaguard_engine.cli import app
from schemaguard_engine.contract import DataContract

runner = CliRunner()


def test_cli_check_exits_zero_for_valid_contract(tmp_path) -> None:
    source = tmp_path / "valid.csv"
    contract_path = tmp_path / "contract.json"
    pd.DataFrame({"amount": [10, 20, 30]}).to_csv(source, index=False)
    DataContract(
        columns={"amount": {"type": "integer", "dtype_family": "numeric"}}
    ).save(contract_path)

    result = runner.invoke(app, ["check", str(source), "--contract", str(contract_path)])

    assert result.exit_code == 0, result.output
    assert "PASS" in result.output


def test_cli_check_exits_one_for_contract_violation(tmp_path) -> None:
    source = tmp_path / "incoming.csv"
    contract_path = tmp_path / "contract.json"
    pd.DataFrame({"amount": ["not-numeric"]}).to_csv(source, index=False)
    DataContract(
        columns={"amount": {"type": "integer", "dtype_family": "numeric"}}
    ).save(contract_path)

    result = runner.invoke(app, ["check", str(source), "--contract", str(contract_path)])

    assert result.exit_code == 1
    assert "FAIL" in result.output


def test_cli_rejects_missing_input_file() -> None:
    result = runner.invoke(app, ["analyze", "missing.csv"])

    assert result.exit_code != 0
    assert "Source file does not exist" in result.output


def test_cli_analyze_displays_profile_for_valid_csv(tmp_path) -> None:
    source = tmp_path / "data.csv"
    pd.DataFrame({"amount": [1, 2, 3], "region": ["n", "s", "n"]}).to_csv(
        source, index=False
    )

    result = runner.invoke(app, ["analyze", str(source)])

    assert result.exit_code == 0, result.output
    assert "SchemaGuard profile" in result.output
    assert "Rows (true count)" in result.output


def test_cli_sample_prints_source_count_and_sample(tmp_path) -> None:
    source = tmp_path / "data.csv"
    pd.DataFrame({"value": [1, 2, 3, 4]}).to_csv(source, index=False)

    result = runner.invoke(app, ["sample", str(source), "--n", "2"])

    assert result.exit_code == 0, result.output
    assert "Source rows: 4" in result.output
    assert "Sampled: 2" in result.output


def test_cli_contract_writes_loadable_contract(tmp_path) -> None:
    source = tmp_path / "data.csv"
    output = tmp_path / "schema.json"
    pd.DataFrame({"amount": [1, 2, 3]}).to_csv(source, index=False)

    result = runner.invoke(app, ["contract", str(source), "-o", str(output)])

    assert result.exit_code == 0, result.output
    assert output.is_file()
    loaded = DataContract.load(output)
    assert "amount" in loaded.columns


def test_cli_clean_writes_validated_standalone_script(tmp_path) -> None:
    source = tmp_path / "data.csv"
    output = tmp_path / "cleaned.py"
    pd.DataFrame({"amount": ["1,000", "2,000", "3,000"]}).to_csv(source, index=False)

    result = runner.invoke(app, ["clean", str(source), "-o", str(output)])

    assert result.exit_code == 0, result.output
    assert output.is_file()
    assert "def transform(df):" in output.read_text(encoding="utf-8")
    assert "Parity validation: True" in result.output


def test_cli_drift_reports_distribution_change(tmp_path) -> None:
    reference = tmp_path / "reference.csv"
    current = tmp_path / "current.csv"
    pd.DataFrame({"amount": list(range(100))}).to_csv(reference, index=False)
    pd.DataFrame({"amount": [value + 1000 for value in range(100)]}).to_csv(
        current, index=False
    )

    result = runner.invoke(app, ["drift", str(reference), str(current)])

    assert result.exit_code == 0, result.output
    assert "amount: PSI=" in result.output
    assert "major" in result.output


def test_cli_check_rejects_missing_contract_file(tmp_path) -> None:
    source = tmp_path / "data.csv"
    pd.DataFrame({"amount": [1, 2, 3]}).to_csv(source, index=False)

    result = runner.invoke(
        app,
        ["check", str(source), "--contract", str(tmp_path / "missing.json")],
    )

    assert result.exit_code != 0
    assert "Contract file does not exist" in result.output
