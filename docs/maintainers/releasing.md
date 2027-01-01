# Release and PyPI publishing

This repository is configured for GitHub Actions Trusted Publishing. It uses OIDC short-lived credentials rather than a stored PyPI API token.

## Before the first public release

1. Create the GitHub repository at `PRIYANSHUSINGH2003/schemaguard` (or update all repository and site URLs if you choose another owner/name).
2. Confirm that `schemaguard-engine` is available on PyPI. The plain name `schemaguard` is already used by a different project, so this release uses a distinct distribution name and the import namespace `schemaguard_engine`.
3. Verify the project name in PyPI, then configure a pending Trusted Publisher for this repository (or add a publisher to an existing project). A pending publisher does **not** reserve the package name until its first successful publish.
4. In PyPI project settings, add a GitHub Actions publisher with owner `PRIYANSHUSINGH2003`, repository `schemaguard`, workflow file `publish.yml`, and environment `pypi`.
5. In GitHub repository settings, create an environment named `pypi`. Require manual approval if desired.
6. In Settings → Pages, set the build and deployment source to **GitHub Actions**.
7. Push the repository and confirm `tests.yml` and `docs.yml` pass.

PyPI project names can be claimed by another publisher at any time. Search results are not a reservation; the PyPI project registration step is the authoritative availability check.

## Publish a release

```bash
# Update the version in pyproject.toml and schemaguard_engine/__init__.py.
# Update CHANGELOG.md, then run:
python -m pip install -e ".[dev,fast,cli]"
ruff check .
pytest
python -m build
python -m twine check dist/*
```

Commit and push the version update, create a GitHub Release with a matching tag (for example `v0.1.0a2`), and publish it. `.github/workflows/publish.yml` builds the distributions and publishes them to PyPI via the configured Trusted Publisher.

## TestPyPI first

For an initial rehearsal, create a separate TestPyPI Trusted Publisher and use the TestPyPI action configuration documented by PyPI. Do not reuse a production PyPI API token in local scripts or commit credentials to the repository.

## Trusted Publishing references

- [Creating a PyPI project with a Trusted Publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)
- [PyPI Trusted Publishers](https://docs.pypi.org/trusted-publishers/)
- [Publishing with a Trusted Publisher](https://docs.pypi.org/trusted-publishers/using-a-publisher/)
- [Python Packaging User Guide](https://packaging.python.org/en/latest/guides/)
