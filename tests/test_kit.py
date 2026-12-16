import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from best_of_n_selection_eval_kit.evals import build_report, golden_checks, report_bytes
from best_of_n_selection_eval_kit.metrics import disagreement_task_ids, evaluate, score_rule
from best_of_n_selection_eval_kit.selectors import (
    first_attempt, oracle, visible_then_most_confident, visible_then_shortest,
)
from best_of_n_selection_eval_kit.suite import build_suite


def attempt(aid, v, h, length=300, conf=0.5):
    return {"attempt_id": aid, "visible_pass": v, "visible_total": 4,
            "hidden_pass": h, "hidden_total": 3,
            "truly_correct": h == 3, "length": length,
            "confidence": conf, "files_touched": 1}


def task(tid, attempts):
    return {"task_id": tid, "category": "mini",
            "solvable": any(a["truly_correct"] for a in attempts),
            "attempts": attempts}


class TestTieBreaking(unittest.TestCase):
    def test_shortest_breaks_visible_tie(self):
        t = task("m", [attempt("a0", 4, 1, length=500),
                       attempt("a1", 4, 3, length=200),
                       attempt("a2", 3, 3, length=100)])
        self.assertEqual(visible_then_shortest(t)["attempt_id"], "a1")

    def test_shortest_prefers_visible_over_length(self):
        t = task("m", [attempt("a0", 2, 3, length=50),
                       attempt("a1", 4, 0, length=900)])
        self.assertEqual(visible_then_shortest(t)["attempt_id"], "a1")

    def test_confidence_breaks_visible_tie(self):
        t = task("m", [attempt("a0", 4, 3, conf=0.5),
                       attempt("a1", 4, 0, conf=0.9)])
        self.assertEqual(visible_then_most_confident(t)["attempt_id"], "a1")

    def test_earliest_breaks_full_tie(self):
        t = task("m", [attempt("a0", 4, 0, length=300, conf=0.7),
                       attempt("a1", 4, 3, length=300, conf=0.7)])
        self.assertEqual(visible_then_shortest(t)["attempt_id"], "a0")
        self.assertEqual(visible_then_most_confident(t)["attempt_id"], "a0")

    def test_first_attempt_ignores_scores(self):
        t = task("m", [attempt("a0", 0, 0), attempt("a1", 4, 3)])
        self.assertEqual(first_attempt(t)["attempt_id"], "a0")

    def test_oracle_picks_correct_else_first(self):
        t = task("m", [attempt("a0", 4, 2), attempt("a1", 1, 3)])
        self.assertEqual(oracle(t)["attempt_id"], "a1")
        u = task("u", [attempt("b0", 4, 2), attempt("b1", 4, 1)])
        self.assertEqual(oracle(u)["attempt_id"], "b0")


class TestDisagreementMiniExample(unittest.TestCase):
    """Hand-computed: 3 tasks.
    m0: visible winner a0 (v4) is hidden-fail, correct a1 exists -> disagree.
    m1: visible winner is the correct attempt -> agree.
    m2: unsolvable -> excluded from disagreement and from solvable accuracy.
    """
    def setUp(self):
        self.tasks = [
            task("m0", [attempt("a0", 4, 2, length=100),
                        attempt("a1", 3, 3, length=100)]),
            task("m1", [attempt("b0", 4, 3, length=100),
                        attempt("b1", 4, 2, length=200)]),
            task("m2", [attempt("c0", 4, 2, length=100),
                        attempt("c1", 3, 1, length=100)]),
        ]

    def test_disagreement_ids_and_rates(self):
        self.assertEqual(disagreement_task_ids(self.tasks), ["m0"])
        r = evaluate(self.tasks)
        self.assertEqual(r["disagreement_rate_all"], round(1 / 3, 4))
        self.assertEqual(r["disagreement_rate_solvable"], 0.5)

    def test_unsolvable_not_in_solvable_accuracy(self):
        r = score_rule(self.tasks, visible_then_shortest)
        # picks: m0 wrong, m1 correct, m2 wrong-but-unsolvable
        self.assertEqual(r["accuracy_all"], round(1 / 3, 4))
        self.assertEqual(r["accuracy_solvable"], 0.5)

    def test_oracle_perfect_on_solvable_only(self):
        r = evaluate(self.tasks)["rules"]["oracle"]
        self.assertEqual(r["accuracy_solvable"], 1.0)
        self.assertEqual(r["accuracy_all"], round(2 / 3, 4))


class TestFullSuite(unittest.TestCase):
    def test_shape_and_traps(self):
        tasks = build_suite()
        self.assertEqual(len(tasks), 24)
        for t in tasks:
            self.assertEqual(len(t["attempts"]), 5)
        self.assertEqual(sum(1 for t in tasks if not t["solvable"]), 4)
        vphf = [a for t in tasks for a in t["attempts"]
                if a["visible_pass"] == 4 and not a["truly_correct"]]
        self.assertGreaterEqual(len(vphf), 12)

    def test_golden_checks_pass(self):
        ok, failures = golden_checks()
        self.assertTrue(ok, failures)

    def test_report_pins(self):
        r = build_report()
        self.assertEqual(r["disagreement_rate_solvable"], 0.6)
        self.assertEqual(r["rules"]["visible_then_shortest"]
                         ["accuracy_solvable"], 0.4)

    def test_determinism_identical_bytes(self):
        self.assertEqual(report_bytes(), report_bytes())
        self.assertEqual(build_suite(), build_suite())


if __name__ == "__main__":
    unittest.main()
