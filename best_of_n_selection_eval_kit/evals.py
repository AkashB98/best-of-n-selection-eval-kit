"""Golden evals: run every pre-declared rule over the golden tasks.

Headline metrics:
- selection accuracy per rule: fraction of tasks whose selected attempt
  passes the hidden tests, scored against the oracle ceiling (the fraction
  of tasks where an oracle that reads hidden outcomes could succeed at all).
- visible-vs-hidden disagreement rate: fraction of tasks where the
  visible-tests-best pick fails the hidden tests.

The report is deterministic: fixed seed, sorted keys, rounded floats, no
timestamps -- ``run_evals.py`` output is byte-stable across runs.
"""
from .fixtures import golden_tasks
from .selectors import RULES, oracle_index, select, selection_correct

def evaluate(tasks=None):
    tasks = golden_tasks() if tasks is None else tasks
    n = len(tasks)
    total_attempts = sum(len(t["attempts"]) for t in tasks)
    oracle_hits = 0
    per_rule = {}
    selected = {r: [] for r in RULES}
    correct = {r: 0 for r in RULES}
    disagreement_tasks = []
    per_task = []
    for ti, task in enumerate(tasks):
        oi = oracle_index(task)
        if oi is not None:
            oracle_hits += 1
        row = {"task_id": task["task_id"], "oracle_index": oi, "selected": {}}
        for rule in RULES:
            idx = select(task, rule, ti)
            ok = selection_correct(task, idx)
            selected[rule].append(idx)
            correct[rule] += int(ok)
            row["selected"][rule] = idx
        vb = selected["visible_tests_best"][ti]
        if not selection_correct(task, vb):
            disagreement_tasks.append(task["task_id"])
        per_task.append(row)
    wasted = round((total_attempts - n) / total_attempts, 4) if total_attempts else 0.0
    for rule in RULES:
        per_rule[rule] = {"selected_indices": selected[rule],
                          "correct": correct[rule],
                          "selection_accuracy": round(correct[rule] / n, 4) if n else 0.0,
                          "wasted_compute": wasted}
    return {"n_tasks": n, "total_attempts": total_attempts,
            "oracle_correct": oracle_hits,
            "oracle_accuracy": round(oracle_hits / n, 4) if n else 0.0,
            "per_rule": per_rule,
            "visible_hidden_disagreement": {
                "count": len(disagreement_tasks),
                "rate": round(len(disagreement_tasks) / n, 4) if n else 0.0,
                "task_ids": disagreement_tasks},
            "per_task": per_task}
