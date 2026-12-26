# Rebase and verification notice

This hardening candidate is based on the previously uploaded SchemaGuard project snapshot, not on a fresh checkout or exact export of the current GitHub `main` branch.

The live repository was last inspected at:

- Repository: `PRIYANSHUSINGH2003/SchemaGuard`
- Branch: `main`
- Observed commit: `d43866224210dcfde5cd033f68621e84cc48e3d8`

The local candidate contains source, tests, docs, and workflow changes that must be reconciled against that exact commit before applying. Do not unpack this archive over a current checkout, and do not blindly apply its patch. In particular, review the contract, code-generation, profiler, workflow, docs, and packaging changes for conflicts and any intervening main-branch changes.

No branch, commit, pull request, merge, PyPI release, or deployment was created by this work. The GitHub branch-creation API returned HTTP 403, and a fresh clone was blocked by DNS/network resolution in the execution environment.

## Minimum integration procedure

1. Clone or fetch the current repository and check out the latest `main`.
2. Create a new feature branch from that exact head.
3. Port the candidate changes file-by-file, resolving rather than suppressing conflicts.
4. Install `.[dev,fast,cli,docs]` on supported Python versions.
5. Run the full tests, Ruff, wheel/sdist builds, Twine checks, and Zensical build.
6. Run the dependency-enabled DuckDB/Polars/PyArrow tests and security scans.
7. Inspect the complete Git diff and package contents before opening a pull request.
8. Wait for new-branch CI and human review before merging or publishing.

## Security boundary

Generated cleaner scripts are executable code. The validation subprocess is short-lived and time-limited, but it is **not an OS sandbox**: it runs with the invoking user's filesystem and network permissions. Review generated scripts before running them against valuable or sensitive data. PII detection remains heuristic and is not a DLP control.
