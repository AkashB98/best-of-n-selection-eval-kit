"""Scoring: selection accuracy and the visible-vs-hidden disagreement rate.

Accuracy is reported two ways, on purpose:
  - accuracy_all:      over every task. Unsolvable tasks count against every
                       rule equally (no pick can be correct there).
  - accuracy_solvable: over tasks where a truly-correct attempt exists.
                       This is the fair comparison — it does not penalise a
                       rule for tasks nobody could have won.

Disagreement: a solvable task is a disagreement task when the canonical
visible-only winner (visible_then_shortest) is NOT truly correct even though
a truly-correct attempt exists — visible tests alone mislead the picker.
The rate is reported over all tasks and over solvable tasks.
"""
from .selectors import all_rules, visible_then_shortest


def score_rule(tasks, rule):
    picks, correct_all, correct_solvable = {}, 0, 0
    n_solvable = sum(1 for t in tasks if t["solvable"])
    for t in tasks:
        pick = rule(t)
        picks[t["task_id"]] = pick["attempt_id"]
        if pick["truly_correct"]:
            correct_all += 1
            if t["solvable"]:
                correct_solvable += 1
    n = len(tasks)
    return {
        "picks": picks,
        "correct": correct_all,
        "accuracy_all": round(correct_all / n, 4) if n else 0.0,
        "accuracy_solvable": round(correct_solvable / n_solvable, 4)
        if n_solvable else 0.0,
    }


def disagreement_task_ids(tasks):
    """Solvable tasks where the visible-test winner is not truly correct."""
    out = []
    for t in tasks:
        if t["solvable"] and not visible_then_shortest(t)["truly_correct"]:
            out.append(t["task_id"])
    return out


def evaluate(tasks):
    rules = {name: score_rule(tasks, fn) for name, fn in all_rules().items()}
    disagree = disagreement_task_ids(tasks)
    n, n_solvable = len(tasks), sum(1 for t in tasks if t["solvable"])
    return {
        "n_tasks": n,
        "n_solvable": n_solvable,
        "n_unsolvable": n - n_solvable,
        "unsolvable_task_ids": [t["task_id"] for t in tasks if not t["solvable"]],
        "disagreement_task_ids": disagree,
        "disagreement_rate_all": round(len(disagree) / n, 4) if n else 0.0,
        "disagreement_rate_solvable": round(len(disagree) / n_solvable, 4)
        if n_solvable else 0.0,
        "rules": rules,
    }
