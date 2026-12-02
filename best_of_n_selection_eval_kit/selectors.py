"""Pre-declared selection rules for best-of-N, plus the oracle.

All rules are declared up front and never tuned on the golden set:

- ``first``: pick attempt index 0.
- ``seeded_random``: pick ``random.Random(SEED + task_index).randrange(N)``
  where ``task_index`` is the task's position in the golden set. Per-task
  seeding makes the pick independent of evaluation order and reproducible.
- ``visible_tests_best``: pick the attempt with the highest visible-test
  score; ties break to the earliest attempt index.
- ``majority_vote``: group attempts by agreement and pick the largest group;
  ties between groups break to the group whose first occurrence is earliest;
  within the winning group, pick its earliest attempt.

AGREEMENT RULE (declared): two attempts "agree" if and only if their output
strings are identical -- exact string equality, no normalisation, no
fuzzy matching. Majority vote is defined entirely by this rule.

The oracle is not a selector a system could deploy: it reads hidden outcomes
and picks the first attempt that passes the hidden tests, or ``None`` when
no attempt does. It defines the ceiling every real rule is scored against.
Selectors other than the oracle never read ``hidden_passed``.
"""
import random
from .fixtures import SEED

RULES = ["first", "seeded_random", "visible_tests_best", "majority_vote"]

def agree(attempt_a, attempt_b):
    """Declared agreement rule: identical output string, exact equality."""
    return attempt_a["output"] == attempt_b["output"]

def select_first(task, task_index=0):
    return 0

def select_seeded_random(task, task_index=0):
    return random.Random(SEED + task_index).randrange(len(task["attempts"]))

def select_visible_tests_best(task, task_index=0):
    best = 0
    for i, a in enumerate(task["attempts"]):
        if a["visible_passed"] > task["attempts"][best]["visible_passed"]:
            best = i
    return best

def select_majority_vote(task, task_index=0):
    # Group indices by identical output string, preserving first-occurrence order.
    groups = {}
    order = []
    for i, a in enumerate(task["attempts"]):
        if a["output"] not in groups:
            groups[a["output"]] = []
            order.append(a["output"])
        groups[a["output"]].append(i)
    winner = max(order, key=lambda out: (len(groups[out]), -groups[out][0]))
    return groups[winner][0]

_SELECTORS = {"first": select_first, "seeded_random": select_seeded_random,
              "visible_tests_best": select_visible_tests_best,
              "majority_vote": select_majority_vote}

def select(task, rule, task_index=0):
    """Apply a named pre-declared rule; returns the selected attempt index."""
    if rule not in _SELECTORS:
        raise ValueError(f"unknown selection rule: {rule}")
    return _SELECTORS[rule](task, task_index)

def oracle_index(task):
    """First attempt passing hidden tests, or None if no attempt does."""
    for i, a in enumerate(task["attempts"]):
        if a["hidden_passed"]:
            return i
    return None

def selection_correct(task, index):
    """A selection is correct iff the selected attempt passes hidden tests."""
    if index is None:
        return False
    return bool(task["attempts"][index]["hidden_passed"])
