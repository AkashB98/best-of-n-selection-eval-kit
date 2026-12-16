#!/usr/bin/env python3
"""Demo: print the per-rule accuracy table + disagreement headline."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from best_of_n_selection_eval_kit.cli import main

if __name__ == "__main__":
    raise SystemExit(main(["demo"]))
