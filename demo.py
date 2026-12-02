#!/usr/bin/env python3
"""Demo: score every golden task with every pre-declared selection rule."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from best_of_n_selection_eval_kit.cli import main
if __name__ == "__main__":
    raise SystemExit(main(["demo"]))
