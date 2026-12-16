"""Best-of-N selection eval kit: how good is your picker, really?"""
from .evals import build_report, golden_checks
from .metrics import evaluate
from .selectors import all_rules
from .suite import build_suite

__all__ = ["all_rules", "build_report", "build_suite", "evaluate",
           "golden_checks"]
