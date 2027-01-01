"""SchemaGuard Engine: data reliability, cleaning plans, and CI contracts."""

from schemaguard_engine.codegen import GeneratedCode, clean
from schemaguard_engine.contract import CheckResult, DataContract, check
from schemaguard_engine.drift import DriftReport, compare
from schemaguard_engine.profiler import ProfileReport, analyze
from schemaguard_engine.sampler import sample_source

__version__ = "0.1.0a2"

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
