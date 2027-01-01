"""Optional Typer + Rich command-line interface (install schemaguard-engine[cli])."""

# Typer declares CLI options through function defaults; these calls are intentional.
# ruff: noqa: B008

from collections.abc import Callable
from functools import wraps
from pathlib import Path
from typing import ParamSpec, TypeVar

import typer
from rich.console import Console
from rich.markup import escape
from rich.table import Table

from schemaguard_engine import analyze, check, clean, compare, sample_source
from schemaguard_engine.contract import DataContract

app = typer.Typer(
    name="schemaguard-engine",
    help="Profile data, generate cleaning code, and enforce data contracts in CI.",
    no_args_is_help=True,
)
console = Console()
P = ParamSpec("P")
R = TypeVar("R")


def _handle_user_errors(function: Callable[P, R]) -> Callable[P, R]:
    @wraps(function)
    def wrapped(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return function(*args, **kwargs)
        except (FileNotFoundError, ImportError, KeyError, TypeError, ValueError) as exc:
            console.print(f"Error: {exc}", style="red", markup=False)
            raise typer.Exit(code=2) from None

    return wrapped


def _source_file(source: Path) -> Path:
    if not source.exists() or not source.is_file():
        raise typer.BadParameter(f"Source file does not exist: {source}")
    return source


@app.command("analyze")
@_handle_user_errors
def analyze_command(
    source: Path = typer.Argument(..., help="CSV, Parquet, or JSON data file."),
    target: str | None = typer.Option(None, "--target", help="Optional supervised target column."),
    sample_size: int = typer.Option(5000, "--sample", min=0, help="Maximum sample rows."),
) -> None:
    """Profile schema, nulls, PII, messy numeric text, and target leakage."""
    report = analyze(_source_file(source), target=target, n=sample_size)
    overview = Table(title="SchemaGuard profile", show_header=True, header_style="bold cyan")
    overview.add_column("Metric")
    overview.add_column("Value", justify="right")
    overview.add_row("Rows (true count)", f"{report.overview['row_count']:,}")
    overview.add_row("Rows sampled", f"{report.overview['sampled_rows']:,}")
    overview.add_row("Columns", str(report.overview["column_count"]))
    overview.add_row("Estimated memory", f"{report.overview['estimated_memory_bytes']:,} bytes")
    overview.add_row("Duplicate sample rows", f"{report.overview['duplicate_row_percentage']:.2f}%")
    console.print(overview)

    columns = Table(title="Column profile", show_header=True, header_style="bold cyan")
    for heading in ("Column", "Semantic type", "Null %", "Cardinality", "PII", "Leakage score"):
        columns.add_column(heading)
    for name, info in report.columns.items():
        columns.add_row(
            name,
            str(info.get("semantic_type", "unknown")),
            f"{info.get('null_percentage', 0.0):.2f}%",
            str(info.get("cardinality", 0)),
            ", ".join(info.get("pii", [])) or "—",
            f"{info['target_predictive_score']:.3f}" if "target_predictive_score" in info else "—",
        )
    console.print(columns)
    for warning in report.warnings:
        console.print(f"[yellow]Warning:[/yellow] {warning}")


@app.command("clean")
@_handle_user_errors
def clean_command(
    source: Path = typer.Argument(..., help="CSV, Parquet, or JSON data file."),
    engine: str = typer.Option("pandas", "--engine", case_sensitive=False, help="pandas or polars."),
    output: Path = typer.Option(Path("clean.py"), "-o", "--output", help="Where to write the generated Python script."),
    target: str | None = typer.Option(None, "--target", help="Target column to protect from cleaning."),
    no_validate: bool = typer.Option(False, "--no-validate", help="Skip generated-script parity validation."),
) -> None:
    """Generate a standalone cleaning script for pandas or Polars."""
    generated = clean(
        _source_file(source), target=target, engine=engine, validate=not no_validate
    )
    destination = generated.save(output)
    console.print(f"[green]Generated {generated.engine} script:[/green] {destination}")
    console.print(f"Plan steps: {len(generated.plan)} | Parity validation: {generated.validation.get('passed', 'skipped')}")


@app.command("contract")
@_handle_user_errors
def contract_command(
    source: Path = typer.Argument(..., help="CSV, Parquet, or JSON data file."),
    output: Path = typer.Option(Path("schema.json"), "-o", "--output", help="Contract JSON path."),
    sample_size: int = typer.Option(5000, "--sample", min=0, help="Maximum sample rows."),
) -> None:
    """Create a JSON data contract from a source profile."""
    report = analyze(_source_file(source), n=sample_size)
    destination = report.contract().save(output)
    console.print(f"[green]Saved data contract:[/green] {destination}")


@app.command("check")
@_handle_user_errors
def check_command(
    source: Path = typer.Argument(..., help="New CSV, Parquet, or JSON dataset."),
    contract_path: Path = typer.Option(..., "--contract", help="Contract JSON created by SchemaGuard."),
) -> None:
    """Check a dataset against a saved contract; exit 1 on violations."""
    _source_file(source)
    if not contract_path.exists():
        raise typer.BadParameter(f"Contract file does not exist: {contract_path}")
    result = check(source, DataContract.load(contract_path))
    console.print(f"Rows checked: {result.rows_checked:,}")
    if result.ok:
        console.print("[green]PASS[/green] Data contract satisfied.")
        return
    for failure in result.failures:
        console.print(f"[red]FAIL[/red] {failure}")
    raise typer.Exit(code=1)


@app.command("sample")
@_handle_user_errors
def sample_command(
    source: Path = typer.Argument(..., help="CSV, Parquet, or JSON data file."),
    n: int = typer.Option(10, min=0, help="Maximum sample rows."),
    random_state: int = typer.Option(42, help="Sampling seed."),
) -> None:
    """Print a deterministic sample and the exact source row count."""
    sample, total_rows = sample_source(_source_file(source), n=n, random_state=random_state)
    console.print(f"Source rows: [bold]{total_rows:,}[/bold] | Sampled: [bold]{len(sample):,}[/bold]")
    table = Table(show_header=True, header_style="bold cyan")
    for column in sample.columns:
        table.add_column(escape(str(column)))
    for values in sample.itertuples(index=False, name=None):
        table.add_row(*(escape(str(value)) for value in values))
    console.print(table)


@app.command("drift")
@_handle_user_errors
def drift_command(
    reference: Path = typer.Argument(..., help="Reference CSV, Parquet, or JSON source."),
    current: Path = typer.Argument(..., help="Current CSV, Parquet, or JSON source."),
) -> None:
    """Compare two datasets for schema and population drift."""
    report = compare(_source_file(reference), _source_file(current))
    console.print(f"Added columns: {report.added_columns or 'none'}")
    console.print(f"Removed columns: {report.removed_columns or 'none'}")
    for name, value in report.psi.items():
        console.print(f"{name}: PSI={value:.3f} ({report.psi_status[name]})")
    for warning in report.warnings:
        console.print(f"[yellow]Warning:[/yellow] {warning}")


if __name__ == "__main__":
    app()
