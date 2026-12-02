import json, pathlib, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from best_of_n_selection_eval_kit.fixtures import SEED, build_task, golden_tasks, load_task
from best_of_n_selection_eval_kit.selectors import (RULES, agree, oracle_index, select,
                                                    selection_correct)
from best_of_n_selection_eval_kit.evals import evaluate
from best_of_n_selection_eval_kit.cli import main as cli_main

def by_id(tid):
    return next(t for t in golden_tasks() if t["task_id"] == tid)

def index_of(tid):
    return next(i for i, t in enumerate(golden_tasks()) if t["task_id"] == tid)

class TestGoldenSet(unittest.TestCase):
    def test_twelve_tasks(self):
        self.assertEqual(len(golden_tasks()), 12)
    def test_four_attempts_each(self):
        for t in golden_tasks():
            self.assertEqual(len(t["attempts"]), 4, t["task_id"])
    def test_four_predeclared_rules(self):
        self.assertEqual(RULES, ["first", "seeded_random", "visible_tests_best", "majority_vote"])
    def test_visible_scores_within_total(self):
        for t in golden_tasks():
            for a in t["attempts"]:
                self.assertGreaterEqual(a["visible_passed"], 0)
                self.assertLessEqual(a["visible_passed"], a["visible_total"])
    def test_exactly_one_unsolvable_task(self):
        unsolvable = [t["task_id"] for t in golden_tasks() if oracle_index(t) is None]
        self.assertEqual(unsolvable, ["t05_no_correct_attempt"])

class TestSelectors(unittest.TestCase):
    def test_first_picks_index_zero(self):
        for ti, t in enumerate(golden_tasks()):
            self.assertEqual(select(t, "first", ti), 0)
    def test_seeded_random_deterministic(self):
        for ti, t in enumerate(golden_tasks()):
            self.assertEqual(select(t, "seeded_random", ti), select(t, "seeded_random", ti))
    def test_seeded_random_in_range(self):
        for ti, t in enumerate(golden_tasks()):
            idx = select(t, "seeded_random", ti)
            self.assertGreaterEqual(idx, 0); self.assertLess(idx, len(t["attempts"]))
    def test_seeded_random_uses_declared_seed(self):
        import random
        t = golden_tasks()[0]
        self.assertEqual(select(t, "seeded_random", 0), random.Random(SEED + 0).randrange(4))
    def test_visible_best_picks_top_visible(self):
        t = by_id("t10_visible_best_correct")
        self.assertEqual(select(t, "visible_tests_best", index_of(t["task_id"])), 1)
    def test_visible_best_tie_breaks_earliest(self):
        task = {"task_id": "tie", "description": "", "attempts": [
            {"output": "a", "visible_passed": 2, "visible_total": 3, "hidden_passed": False},
            {"output": "b", "visible_passed": 2, "visible_total": 3, "hidden_passed": True}]}
        self.assertEqual(select(task, "visible_tests_best", 0), 0)
    def test_majority_picks_shared_correct(self):
        t = by_id("t03_majority_correct")
        idx = select(t, "majority_vote", index_of(t["task_id"]))
        self.assertEqual(idx, 1); self.assertTrue(selection_correct(t, idx))
    def test_majority_can_be_wrong_on_common_failure(self):
        t = by_id("t04_majority_wrong_common_failure")
        idx = select(t, "majority_vote", index_of(t["task_id"]))
        self.assertEqual(idx, 0); self.assertFalse(selection_correct(t, idx))
    def test_majority_tie_breaks_to_earliest_group(self):
        t = by_id("t09_majority_tie_two_two")
        self.assertEqual(select(t, "majority_vote", index_of(t["task_id"])), 0)
    def test_agreement_is_identical_output_string(self):
        a = {"output": "x"}; b = {"output": "x"}; c = {"output": "x "}; d = {"output": "X"}
        self.assertTrue(agree(a, b)); self.assertFalse(agree(a, c)); self.assertFalse(agree(a, d))
    def test_unknown_rule_raises(self):
        with self.assertRaises(ValueError):
            select(golden_tasks()[0], "hidden_tests_best", 0)
    def test_oracle_picks_first_hidden_pass(self):
        t = by_id("t03_majority_correct")
        self.assertEqual(oracle_index(t), 1)
    def test_oracle_none_when_no_correct_attempt(self):
        self.assertIsNone(oracle_index(by_id("t05_no_correct_attempt")))

class TestFixtureFiles(unittest.TestCase):
    def test_build_and_load_roundtrip(self):
        spec = by_id("t03_majority_correct")
        with tempfile.TemporaryDirectory() as td:
            dest = build_task(spec, pathlib.Path(td) / spec["task_id"])
            self.assertTrue((dest / "attempts" / "attempt_00.txt").is_file())
            self.assertTrue((dest / "outcomes.json").is_file())
            self.assertFalse((dest / ".git").exists())
            self.assertEqual(load_task(dest), spec)

class TestEvals(unittest.TestCase):
    def test_oracle_accuracy(self):
        self.assertEqual(evaluate()["oracle_accuracy"], round(11 / 12, 4))
    def test_first_accuracy(self):
        self.assertEqual(evaluate()["per_rule"]["first"]["selection_accuracy"], round(4 / 12, 4))
    def test_visible_best_accuracy(self):
        self.assertEqual(evaluate()["per_rule"]["visible_tests_best"]["selection_accuracy"], round(5 / 12, 4))
    def test_majority_accuracy(self):
        self.assertEqual(evaluate()["per_rule"]["majority_vote"]["selection_accuracy"], round(5 / 12, 4))
    def test_no_rule_beats_oracle(self):
        r = evaluate()
        for rule in RULES:
            self.assertLessEqual(r["per_rule"][rule]["selection_accuracy"], r["oracle_accuracy"])
    def test_disagreement_rate(self):
        d = evaluate()["visible_hidden_disagreement"]
        self.assertEqual(d["count"], 7); self.assertEqual(d["rate"], round(7 / 12, 4))
        self.assertIn("t02_visible_overfit", d["task_ids"])
        self.assertNotIn("t10_visible_best_correct", d["task_ids"])
    def test_evals_deterministic(self):
        self.assertEqual(evaluate(), evaluate())
    def test_report_json_byte_stable(self):
        a = json.dumps(evaluate(), indent=2, sort_keys=True)
        b = json.dumps(evaluate(), indent=2, sort_keys=True)
        self.assertEqual(a, b)

class TestCli(unittest.TestCase):
    def test_cli_demo_exits_zero(self):
        self.assertEqual(cli_main(["demo"]), 0)
    def test_cli_show_known_task(self):
        self.assertEqual(cli_main(["show", "t01_visible_and_hidden_agree"]), 0)
    def test_cli_show_unknown_task(self):
        self.assertEqual(cli_main(["show", "nope"]), 2)

if __name__ == "__main__":
    unittest.main()
