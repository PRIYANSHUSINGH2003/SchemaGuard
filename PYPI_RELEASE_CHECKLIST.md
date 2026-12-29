# SchemaGuard PyPI Release Checklist

## 1. Version decision — do this before creating the GitHub Release

The current `main` branch metadata has:

- `pyproject.toml`: `version = "0.1.0"`
- `schemaguard_engine/__init__.py`: `__version__ = "0.1.0"`
- `pyproject.toml`: `Development Status :: 3 - Alpha`
- `CHANGELOG.md`: the initial `0.1.0` entry is described as an alpha, and additional hardening work is currently under `Unreleased`.

A GitHub Release's **Pre-release** checkbox does not alter the Python package version sent to PyPI. Under the Python packaging version scheme, an alpha pre-release should use a version such as `0.1.0a1`; `0.1.0` is a final-release version.

**Recommended first public alpha:** `0.1.0a1` in package metadata and `v0.1.0a1` as the Git tag.

Before tagging, make these changes on `main`:

1. Change `[project].version` in `pyproject.toml` from `0.1.0` to `0.1.0a1`.
2. Change `__version__` in `schemaguard_engine/__init__.py` to `0.1.0a1`.
3. Update the README's displayed alpha version to `0.1.0a1`.
4. Move the current `Unreleased` changelog bullets into a new `0.1.0a1 — Initial alpha` section, and include the initial feature list currently under `0.1.0`. Do not leave the same changes listed as both Unreleased and released.
5. Search the repository for hard-coded `0.1.0` release references and update only references that describe this release. Do not change unrelated semantic examples.
6. Commit and push these version-alignment changes to `main` before creating the tag.

Do **not** create tag `v0.1.0a1` while either package version source still says `0.1.0`: the publishing workflow builds from the tagged source, so it would publish the version from `pyproject.toml`, not the GitHub UI's pre-release flag.

If you intentionally want a final PyPI version instead, keep `0.1.0`, use tag `v0.1.0`, and leave the GitHub Pre-release checkbox unchecked. Do not mix the two choices.

## 2. Local validation on the exact commit to be tagged

Use a clean virtual environment and run:

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[dev,fast,cli]"
ruff check .
pytest -q
python -m build
python -m twine check dist/*
```

Then inspect the built metadata and contents:

```bash
python -m pip install --force-reinstall --no-deps dist/*.whl
python -c "import schemaguard_engine; print(schemaguard_engine.__version__)"
python -m pip show schemaguard-engine
```

Confirm the printed version equals `0.1.0a1`. Inspect the sdist to ensure it contains the license, README, changelog, and the `schemaguard_engine` package. The repository's `MANIFEST.in` currently includes these files and the test/docs sources.

Do not claim all optional integrations are covered unless the environment installs the extras and their tests actually run. The optional `fast` extra contains DuckDB, Polars, and PyArrow.

## 3. PyPI Trusted Publisher setup

The current `.github/workflows/publish.yml` is configured to:

- Trigger when a GitHub Release is published.
- Build wheel and source distributions from the release tag.
- Run `python -m twine check dist/*`.
- Upload the distributions as a workflow artifact.
- Publish to the production PyPI index using `pypa/gh-action-pypi-publish@release/v1` and OIDC Trusted Publishing.

Its environment is exactly `pypi`, and the publish job has `id-token: write`.

Configure the PyPI Trusted Publisher with:

| Field | Value |
|---|---|
| PyPI project name | `schemaguard-engine` |
| Owner | `PRIYANSHUSINGH2003` |
| Repository | `SchemaGuard` |
| Workflow filename | `publish.yml` |
| GitHub environment | `pypi` |

The repository name above follows the current GitHub repository URL's canonical capitalization. Match the value shown by GitHub/PyPI's publisher form if it normalizes the case.

If the project does not exist on PyPI yet, configure a **pending publisher** from the PyPI account's Publishing page. A pending publisher does not reserve the name; only a successful first publish creates the project. Verify that `schemaguard-engine` is still available immediately before publishing. Do not infer availability from search results.

In GitHub repository Settings → Environments, create an environment named `pypi`. Protect it with required reviewers/manual approval so a release event cannot publish to PyPI without approval.

## 4. Create the GitHub Release

Use these exact values after the version-alignment commit is on `main`:

- **Choose a tag:** `v0.1.0a1` (create a new tag when publishing)
- **Target:** `main`
- **Release title:** `SchemaGuard Engine v0.1.0a1 — Initial Alpha Release`
- **Pre-release:** checked
- **Release label:** leave as `None`
- **Set as latest release:** do not force an alpha to be treated as the stable latest release; keep GitHub's default behavior.
- **Release description:** paste the complete contents of `GITHUB_RELEASE_v0.1.0a1.md`.

The release description is curated rather than generated from commit messages. This makes the install command, scope, limitations, and alpha status clear to users.

## 5. Assets to attach

No manual binary attachment is required for the current workflow to publish to PyPI. GitHub automatically provides source-code ZIP and tar.gz archives for the tag. The workflow builds the wheel and sdist and transfers them internally to the publish job.

If you want downloadable Python distribution files attached to the GitHub Release as well, build them from the exact tagged commit and attach only:

- `dist/schemaguard_engine-0.1.0a1-py3-none-any.whl`
- `dist/schemaguard_engine-0.1.0a1.tar.gz`

Do not attach the docs-only ZIP, the full repository working ZIP, virtual environments, caches, or unrelated files.

## 6. After publishing

1. Open the GitHub Actions run created by the published release event. Confirm both Build distributions and Publish to PyPI succeed.
2. Open `https://pypi.org/project/schemaguard-engine/` and confirm version `0.1.0a1`, metadata, README rendering, license, and wheel/sdist files.
3. Test in a fresh environment:

   ```bash
   python -m pip install --pre "schemaguard-engine[fast,cli]==0.1.0a1"
   python -c "import schemaguard_engine; print(schemaguard_engine.__version__)"
   sguard --help
   ```

4. Confirm documentation and repository links resolve and the published package imports successfully.
5. Keep the GitHub Release marked as a pre-release while the package is in the alpha stage.

## 7. Important workflow note

The current `publish.yml` publishes to **production PyPI**. It is not a TestPyPI workflow. For a rehearsal, create a separate TestPyPI workflow and separate Trusted Publisher/environment configuration (for example, `testpypi`) that explicitly sets the TestPyPI repository URL. Do not assume that running the current workflow will publish to TestPyPI.
