# Security Policy

## Supported versions

Security fixes are currently applied to the latest released version. SchemaGuard is an alpha project, so users should review source code and test behavior before deploying it in sensitive environments.

## Reporting a vulnerability

Please do not publish credentials, sensitive datasets, or exploit details in a public issue. Use GitHub's private vulnerability reporting feature for this repository when it is enabled. If private reporting is unavailable, open a minimal issue asking for a private contact channel without including exploit details.

PII detection in SchemaGuard is heuristic and must not be treated as a security boundary or a data-loss-prevention control.


## Safe handling of generated artifacts

Generated cleaning scripts are executable Python programs. Inspect them before running them, especially when source datasets or contract inputs come from outside your trust boundary. SchemaGuard rejects unsupported object-valued fill literals and arbitrary Python objects in object-dtype DataFrame columns before stringification or source generation. Validation compiles the script and runs its transform in a short-lived child process with a timeout; this is process isolation, not an operating-system sandbox. Sample-level validation is not a security review of the generated script.

Detected PII columns are excluded from inferred column-level cleaning operations and sample-derived numeric bounds, imputation values, and categorical contract allow-lists where detection succeeds. Detection is heuristic and may miss sensitive fields; do not treat this behavior as DLP or as a guarantee that generated artifacts contain no personal or confidential data.
