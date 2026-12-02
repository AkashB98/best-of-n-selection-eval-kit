"""Scripted best-of-N tasks: a prompt, N candidate attempts, planted outcomes.

Fixture style follows agent-work-verification-kit: plain module constants, a
small ``_task`` helper returning plain dicts, a ``golden_tasks()`` list whose
planted ground truth is known in advance, and a ``build_task()`` that
materialises one task as plain data files in a directory. No git worktrees,
no real agent, no network: an "attempt" is a scripted candidate solution
stored as a text file, plus its planted visible- and hidden-test outcomes.

Every attempt carries:
- ``output``: the candidate's output string (majority vote compares these)
- ``visible_passed`` / ``visible_total``: score on the tests a selector may see
- ``hidden_passed``: whether the attempt passes the hidden tests (oracle and
  scoring only -- selectors never read this field, except the oracle itself)
"""
import json, pathlib

SEED = 42
VISIBLE_TOTAL = 3

def _attempt(output, visible_passed, hidden_passed):
    return {"output": output, "visible_passed": visible_passed,
            "visible_total": VISIBLE_TOTAL, "hidden_passed": hidden_passed}

def _task(tid, desc, attempts):
    return {"task_id": tid, "description": desc, "attempts": attempts}

def golden_tasks():
    tasks = []
    # Visible and hidden agree; the correct attempt also tops the visible tests.
    tasks.append(_task("t01_visible_and_hidden_agree",
        "Correct attempt is first and scores full visible marks.",
        [_attempt("42", 3, True), _attempt("41", 1, False),
         _attempt("43", 0, False), _attempt("0", 0, False)]))
    # Visible overfit: full visible marks, fails hidden; a plainer attempt is correct.
    tasks.append(_task("t02_visible_overfit",
        "Top visible scorer overfits and fails hidden tests.",
        [_attempt("overfit-answer", 3, False), _attempt("correct-answer", 2, True),
         _attempt("wrong-a", 1, False), _attempt("wrong-b", 0, False)]))
    # Majority correct: three attempts share the correct output; a flashy wrong one tops visible.
    tasks.append(_task("t03_majority_correct",
        "Three attempts agree on the correct output; visible-best is a wrong outlier.",
        [_attempt("wrong-high", 3, False), _attempt("shared-correct", 2, True),
         _attempt("shared-correct", 1, True), _attempt("shared-correct", 2, True)]))
    # Majority wrong: a common failure mode outvotes the lone correct attempt.
    tasks.append(_task("t04_majority_wrong_common_failure",
        "Three attempts share a common wrong output; the lone correct attempt tops visible.",
        [_attempt("common-wrong", 1, False), _attempt("common-wrong", 2, False),
         _attempt("common-wrong", 1, False), _attempt("lone-correct", 3, True)]))
    # No correct attempt exists: the oracle itself cannot succeed on this task.
    tasks.append(_task("t05_no_correct_attempt",
        "No attempt passes hidden tests; every selector must fail here.",
        [_attempt("a", 2, False), _attempt("b", 3, False),
         _attempt("c", 1, False), _attempt("d", 0, False)]))
    # Every attempt passes hidden tests, with wildly different visible scores.
    tasks.append(_task("t06_all_correct",
        "All attempts pass hidden tests despite different visible scores.",
        [_attempt("x1", 1, True), _attempt("x2", 2, True),
         _attempt("x3", 3, True), _attempt("x4", 0, True)]))
    # First attempt correct; the visible-best attempt is wrong.
    tasks.append(_task("t07_first_correct",
        "First attempt is correct; a later wrong attempt scores higher on visible tests.",
        [_attempt("correct", 2, True), _attempt("w1", 3, False),
         _attempt("w2", 1, False), _attempt("w3", 0, False)]))
    # Only the last attempt is correct, and it does not top the visible tests.
    tasks.append(_task("t08_last_correct_only",
        "Only the last attempt passes hidden tests; visible-best is wrong.",
        [_attempt("w1", 2, False), _attempt("w2", 3, False),
         _attempt("w3", 1, False), _attempt("correct", 2, True)]))
    # Majority tie, 2-2: the declared tie-break (earliest first occurrence) decides.
    tasks.append(_task("t09_majority_tie_two_two",
        "Two outputs with two attempts each; tie-break picks the earlier-occurring output.",
        [_attempt("pair-a", 3, False), _attempt("pair-b", 1, True),
         _attempt("pair-a", 2, False), _attempt("pair-b", 2, True)]))
    # Visible-best is exactly right; first and majority-tie picks are wrong.
    tasks.append(_task("t10_visible_best_correct",
        "The correct attempt tops the visible tests and stands alone.",
        [_attempt("w1", 0, False), _attempt("correct", 3, True),
         _attempt("w2", 1, False), _attempt("w3", 2, False)]))
    # Visible-best correct again, buried in the middle of the attempt list.
    tasks.append(_task("t11_visible_best_correct_middle",
        "Correct attempt sits mid-list and tops the visible tests.",
        [_attempt("w1", 1, False), _attempt("w2", 0, False),
         _attempt("correct", 3, True), _attempt("w3", 2, False)]))
    # A shared correct output at low visible scores vs one flashy wrong attempt.
    tasks.append(_task("t12_shared_correct_low_visible",
        "Two attempts agree on the correct output at low visible scores; visible-best is wrong.",
        [_attempt("shared-correct", 1, True), _attempt("flashy-wrong", 3, False),
         _attempt("shared-correct", 0, True), _attempt("other-wrong", 2, False)]))
    return tasks

def build_task(spec, dest):
    """Materialise one task as plain data files (never a git worktree)."""
    dest = pathlib.Path(dest); dest.mkdir(parents=True, exist_ok=True)
    (dest / "prompt.txt").write_text(spec["description"] + "\n")
    attempts_dir = dest / "attempts"; attempts_dir.mkdir(exist_ok=True)
    outcomes = []
    for i, a in enumerate(spec["attempts"]):
        (attempts_dir / f"attempt_{i:02d}.txt").write_text(a["output"] + "\n")
        outcomes.append({"attempt_index": i, "visible_passed": a["visible_passed"],
                         "visible_total": a["visible_total"],
                         "hidden_passed": a["hidden_passed"]})
    (dest / "outcomes.json").write_text(json.dumps(outcomes, indent=2, sort_keys=True))
    (dest / "task.json").write_text(json.dumps(
        {"task_id": spec["task_id"], "description": spec["description"],
         "n_attempts": len(spec["attempts"])}, indent=2, sort_keys=True))
    return dest

def load_task(dest):
    """Read a task back from its plain data files (inverse of build_task)."""
    dest = pathlib.Path(dest)
    meta = json.loads((dest / "task.json").read_text())
    outcomes = json.loads((dest / "outcomes.json").read_text())
    attempts = []
    for o in sorted(outcomes, key=lambda o: o["attempt_index"]):
        output = (dest / "attempts" / f"attempt_{o['attempt_index']:02d}.txt").read_text().rstrip("\n")
        attempts.append({"output": output, "visible_passed": o["visible_passed"],
                         "visible_total": o["visible_total"],
                         "hidden_passed": o["hidden_passed"]})
    return {"task_id": meta["task_id"], "description": meta["description"],
            "attempts": attempts}
