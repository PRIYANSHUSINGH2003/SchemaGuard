# Contributing to SchemaGuard

Thank you for considering a contribution.

## Set up a development environment

```bash
git clone https://github.com/PRIYANSHUSINGH2003/SchemaGuard.git
cd schemaguard
python -m venv .venv
# Activate the virtual environment, then:
python -m pip install --upgrade pip
python -m pip install -e ".[dev,fast,cli,docs]"
```

## Run quality checks

```bash
ruff check .
pytest
python -m build
python -m twine check dist/*
zensical build --clean
```

## Pull request expectations

- Explain the problem and the behavior change.
- Add a focused regression test.
- Update documentation and changelog when the public behavior changes.
- Keep optional dependencies optional and test both fast and fallback paths.
- Do not commit private data, secrets, API keys, or generated datasets.
- Do not claim performance gains without reproducible measurements.

For larger changes, open an issue first so API stability and compatibility can be discussed.
