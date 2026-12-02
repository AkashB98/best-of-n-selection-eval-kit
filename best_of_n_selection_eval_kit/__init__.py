"""best-of-n-selection-eval-kit: measure how well selection rules pick the
one attempt out of N that actually passes hidden tests."""
from .selectors import RULES, agree, oracle_index, select, selection_correct
from .evals import evaluate
__all__ = ["RULES", "agree", "oracle_index", "select", "selection_correct", "evaluate"]
