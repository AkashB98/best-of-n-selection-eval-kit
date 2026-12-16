"""Golden evals: build the report and check it against pinned expectations.

The report is deterministic — fixed seed, sorted keys, no timestamps — so
eval_report.json is byte-stable across runs. Planted disagreement cases are
pinned by task id: if the suite or a rule changes behaviour, the golden
check fails loudly instead of silently drifting.
"""
import json

from .metrics import evaluate
from .suite import build_suite, visible_pass_hidden_fail_attempts

# Pinned by construction (see suite.CATEGORIES / _TEMPLATES):
# trap_visible tasks 08-13 and hard tasks 18-19 mislead the visible winner.
PINNED_DISAGREEMENT_TASK_IDS = [
    "task-08", "task-09", "task-10", "task-11", "task-12", "task-13",
    "task-18", "task-19",
]
PINNED_UNSOLVABLE_TASK_IDS = ["task-20", "task-21", "task-22", "task-23"]
# trap_confidence tasks 14-17: visible winner (shortest) is wrong too.
PINNED_CONFIDENCE_TRAP_IDS = ["task-14", "task-15", "task-16", "task-17"]


def build_report():
    tasks = build_suite()
    result = evaluate(tasks)
    return {
        "kit": "best-of-n-selection-eval-kit",
        "seed": 42,
        "n_attempts_per_task": 5,
        **result,
        "visible_pass_hidden_fail_attempt_ids":
            visible_pass_hidden_fail_attempts(tasks),
        "planted_disagreement_task_ids": PINNED_DISAGREEMENT_TASK_IDS,
    }


def report_bytes():
    return json.dumps(build_report(), indent=2, sort_keys=True) + "\n"


def golden_checks(report=None):
    """Return (ok, failures). Expectations are exact, not thresholds."""
    r = report if report is not None else build_report()
    failures = []

    def expect(cond, msg):
        if not cond:
            failures.append(msg)

    expect(r["n_tasks"] == 24, f"n_tasks {r['n_tasks']} != 24")
    expect(r["n_solvable"] == 20, f"n_solvable {r['n_solvable']} != 20")
    expect(r["unsolvable_task_ids"] == PINNED_UNSOLVABLE_TASK_IDS,
           f"unsolvable ids drifted: {r['unsolvable_task_ids']}")
    expect(r["disagreement_task_ids"] == sorted(
        PINNED_DISAGREEMENT_TASK_IDS + PINNED_CONFIDENCE_TRAP_IDS),
        f"disagreement ids drifted: {r['disagreement_task_ids']}")
    expect(r["disagreement_rate_solvable"] == 0.6,
           f"disagreement_rate_solvable {r['disagreement_rate_solvable']} != 0.6")
    expect(r["disagreement_rate_all"] == 0.5,
           f"disagreement_rate_all {r['disagreement_rate_all']} != 0.5")

    rules = r["rules"]
    expect(rules["oracle"]["accuracy_solvable"] == 1.0,
           "oracle must be perfect on solvable tasks")
    expect(rules["oracle"]["accuracy_all"] == round(20 / 24, 4),
           "oracle accuracy_all must equal the solvable share")
    for name in ("first_attempt", "visible_then_shortest",
                 "visible_then_most_confident", "random_fixed_seed"):
        expect(rules[name]["accuracy_solvable"] < 1.0,
               f"{name} unexpectedly perfect — trap may be broken")
    expect(rules["visible_then_shortest"]["accuracy_solvable"] == 0.4,
           "visible_then_shortest solvable accuracy drifted: "
           f"{rules['visible_then_shortest']['accuracy_solvable']}")
    expect(len(r["visible_pass_hidden_fail_attempt_ids"]) >= 12,
           "too few planted visible-pass/hidden-fail attempts")
    return (not failures, failures)
