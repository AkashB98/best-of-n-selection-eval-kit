#!/usr/bin/env python3
"""Golden-eval check: exit 0 when every pinned expectation holds."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from best_of_n_selection_eval_kit.evals import golden_checks

if __name__ == "__main__":
    ok, failures = golden_checks()
    for f in failures:
        print(f"FAIL: {f}")
    print("golden evals: PASS" if ok else "golden evals: FAIL")
    raise SystemExit(0 if ok else 1)
