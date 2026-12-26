# Contributing

Contributions are welcome. Please open an issue before a large behavior change so the expected API and compatibility impact can be discussed.

## Development setup

```bash
git clone https://github.com/PRIYANSHUSINGH2003/SchemaGuard.git
cd schemaguard
python -m venv .venv
# Activate the environment, then:
python -m pip install --upgrade pip
python -m pip install -e ".[dev,fast,cli,docs]"
```

## Quality checks

```bash
ruff check .
pytest
python -m build
python -m twine check dist/*
zensical build --clean
```

Tests that require optional engines should be run with `.[fast]` installed. Add focused regression tests for bug fixes and keep optional-dependency behavior explicit.

## Pull requests

- Explain the user-visible behavior change.
- Add or update tests and documentation.
- Avoid claiming performance improvements without a reproducible benchmark.
- Keep generated transformations reviewable and conservative.
- Do not commit real datasets, credentials, or personally identifiable information.
