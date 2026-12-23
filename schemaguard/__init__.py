"""SchemaGuard: data reliability, cleaning plans, and CI contracts."""

from schemaguard.codegen import GeneratedCode, clean
from schemaguard.contract import CheckResult, DataContract, check
from schemaguard.drift import DriftReport, compare
from schemaguard.profiler import ProfileReport, analyze
from schemaguard.sampler import sample_source

__version__ = "0.1.0"

__all__ = [
    "CheckResult",
    "DataContract",
    "DriftReport",
    "GeneratedCode",
    "ProfileReport",
    "analyze",
    "check",
    "clean",
    "compare",
    "sample_source",
]
