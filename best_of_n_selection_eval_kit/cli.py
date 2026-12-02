"""CLI: demo (score the golden set), evals (full JSON report), show (one task)."""
import argparse, json
from .fixtures import golden_tasks
from .selectors import RULES, oracle_index, select, selection_correct
from .evals import evaluate

def _demo():
    report = evaluate()
    for ti, task in enumerate(golden_tasks()):
        picks = " ".join(f"{r}={select(task, r, ti)}" for r in RULES)
        print(f"{task['task_id']}: oracle={oracle_index(task)} {picks}")
    print(f"oracle_accuracy={report['oracle_accuracy']} "
          f"visible_hidden_disagreement_rate={report['visible_hidden_disagreement']['rate']}")
    for rule in RULES:
        print(f"{rule}: selection_accuracy={report['per_rule'][rule]['selection_accuracy']}")
    return 0

def main(argv=None):
    ap = argparse.ArgumentParser(prog="best-of-n-selection-eval-kit")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo")
    sub.add_parser("evals")
    s = sub.add_parser("show"); s.add_argument("task_id")
    args = ap.parse_args(argv)
    if args.cmd == "demo":
        return _demo()
    if args.cmd == "evals":
        print(json.dumps(evaluate(), indent=2, sort_keys=True)); return 0
    if args.cmd == "show":
        for ti, task in enumerate(golden_tasks()):
            if task["task_id"] == args.task_id:
                out = {"task_id": task["task_id"], "oracle_index": oracle_index(task),
                       "selected": {r: select(task, r, ti) for r in RULES},
                       "selected_correct": {r: selection_correct(task, select(task, r, ti)) for r in RULES}}
                print(json.dumps(out, indent=2, sort_keys=True)); return 0
        print(f"unknown task_id: {args.task_id}"); return 2
    return 2

if __name__ == "__main__":
    raise SystemExit(main())
