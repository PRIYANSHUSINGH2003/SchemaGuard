"""Console-script entry point with a helpful message when CLI extras are absent."""

import sys


def app() -> None:
    try:
        from schemaguard_engine.cli import app as typer_app
    except ModuleNotFoundError as exc:
        missing_root = (exc.name or "").split(".", maxsplit=1)[0]
        if missing_root not in {"typer", "rich"}:
            raise
        print(
            "The SchemaGuard CLI needs optional dependencies. Install them with: "
            "python -m pip install 'schemaguard-engine[cli]'",
            file=sys.stderr,
        )
        raise SystemExit(2) from None
    typer_app()


if __name__ == "__main__":
    app()
