#!/usr/bin/env python3
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from best_of_n_selection_eval_kit.evals import evaluate

def main():
    root = pathlib.Path(__file__).parent
    report = evaluate()
    (root / "eval_report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"n_tasks": report["n_tasks"],
                      "oracle_accuracy": report["oracle_accuracy"],
                      "visible_hidden_disagreement": report["visible_hidden_disagreement"],
                      "per_rule": {r: v["selection_accuracy"] for r, v in report["per_rule"].items()}},
                     indent=2, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
