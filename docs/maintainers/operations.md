# Repository operations

## Branch protections

For a public project, protect `main` with required status checks for the Python test matrix. Require pull-request review when there are multiple maintainers and block force pushes to the default branch.

## Suggested issue labels

`bug`, `feature`, `documentation`, `good first issue`, `needs benchmark`, `security`, `breaking change`.

## Suggested release checklist

- [ ] Tests pass on Python 3.10–3.13.
- [ ] Ruff passes.
- [ ] Optional-dependency test matrix passes.
- [ ] README and docs reflect actual CLI and API behavior.
- [ ] Changelog and version are updated.
- [ ] Wheel and sdist pass `twine check`.
- [ ] GitHub release tag matches `pyproject.toml` version.
- [ ] PyPI Trusted Publishing upload succeeds.
- [ ] Docs website is deployed and links resolve.
