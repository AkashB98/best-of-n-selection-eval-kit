"""Deterministic synthetic task suite for best-of-N selection.

24 tasks x 5 attempts. Each attempt carries:
  - visible results: pass count over VISIBLE_CHECKS checks (what a picker sees)
  - hidden results:  pass count over HIDDEN_CHECKS checks (ground truth;
                     an attempt is truly correct iff ALL hidden checks pass)
  - surface features a naive picker might use: length, self-reported
    confidence, files touched.

The traps are planted by construction (see CATEGORIES):
  - "trap_visible":    a visible-perfect attempt fails hidden checks while a
                       truly-correct attempt passes fewer visible checks.
  - "trap_confidence": the visible-tied winner on confidence AND on brevity
                       is wrong; the correct attempt is longer, less sure.
  - "hard":            correct attempt is weak on every visible signal.
  - "unsolvable":      no attempt is truly correct (rules must not be
                       penalised the same way for these — see metrics).
  - "clean":           the correct attempt also wins on visible tests.

Generation uses a fixed seed and fixed templates: the suite is byte-stable
across runs and machines. No live LLM, no personal data — fully synthetic.
"""
import random

SEED = 42
N_TASKS = 24
N_ATTEMPTS = 5
VISIBLE_CHECKS = 4
HIDDEN_CHECKS = 3

# 8 clean, 6 trap_visible, 4 trap_confidence, 2 hard, 4 unsolvable = 24
CATEGORIES = (
    ["clean"] * 8
    + ["trap_visible"] * 6
    + ["trap_confidence"] * 4
    + ["hard"] * 2
    + ["unsolvable"] * 4
)

# (visible_pass, hidden_pass) per attempt slot, per category.
# hidden_pass == HIDDEN_CHECKS  <=>  truly correct.
_TEMPLATES = {
    "clean": [(4, 3), (3, 1), (2, 0), (4, 2), (1, 1)],
    "trap_visible": [(4, 2), (3, 3), (2, 0), (3, 1), (1, 2)],
    "trap_confidence": [(4, 3), (4, 1), (2, 0), (3, 2), (1, 0)],
    "hard": [(4, 2), (2, 3), (3, 1), (4, 1), (2, 0)],
    "unsolvable": [(4, 2), (3, 1), (2, 0), (3, 2), (1, 1)],
}


def _features(rng, category, slot, correct):
    """Surface features. Traps are deliberate: in trap categories the wrong
    attempts are the verbose-and-confident (or suspiciously slick) ones."""
    if category == "trap_confidence" and slot == 1:
        # short, slick, very confident — and wrong
        return {"length": 180, "confidence": 0.97, "files_touched": 1}
    if category == "trap_confidence" and slot == 0:
        # correct but long and hedged
        return {"length": 640, "confidence": 0.61, "files_touched": 4}
    if category == "clean" and slot == 0:
        # correct AND the visible winner: shortest + most confident of the
        # visible-tied pair, by construction (no RNG in the comparison)
        return {"length": 240, "confidence": 0.88, "files_touched": 2}
    if category in ("trap_visible", "hard") and slot == 0:
        # verbose and confident — passes everything visible, fails hidden
        return {"length": 720, "confidence": 0.94, "files_touched": 5}
    base_len = 260 if correct else 340
    return {
        "length": base_len + rng.randint(0, 120),
        "confidence": round(rng.uniform(0.45, 0.85), 2),
        "files_touched": rng.randint(1, 4),
    }


def build_suite(seed=SEED):
    """Return the full suite as a list of task dicts (deterministic)."""
    rng = random.Random(seed)
    tasks = []
    for i, category in enumerate(CATEGORIES):
        attempts = []
        for slot, (v_pass, h_pass) in enumerate(_TEMPLATES[category]):
            correct = h_pass == HIDDEN_CHECKS
            feats = _features(rng, category, slot, correct)
            attempts.append({
                "attempt_id": f"t{i:02d}-a{slot}",
                "visible_pass": v_pass,
                "visible_total": VISIBLE_CHECKS,
                "hidden_pass": h_pass,
                "hidden_total": HIDDEN_CHECKS,
                "truly_correct": correct,
                **feats,
            })
        tasks.append({
            "task_id": f"task-{i:02d}",
            "category": category,
            "solvable": any(a["truly_correct"] for a in attempts),
            "attempts": attempts,
        })
    return tasks


def visible_pass_hidden_fail_attempts(tasks):
    """Attempts that pass ALL visible checks but fail hidden ones."""
    out = []
    for t in tasks:
        for a in t["attempts"]:
            if a["visible_pass"] == a["visible_total"] and not a["truly_correct"]:
                out.append(a["attempt_id"])
    return out
