"""Pre-declared selection rules. Every rule is declared before it is run —
no peeking at hidden results except the oracle, which is the upper bound
and is labelled as such. Rules see only: visible_pass, length, confidence,
files_touched, and attempt order. (hidden_* fields are ground truth for
scoring, never inputs — the oracle is the single documented exception.)
"""
import random

RANDOM_SEED = 2024


def first_attempt(task):
    """Baseline: take attempt 0, ignore everything."""
    return task["attempts"][0]


def visible_then_shortest(task):
    """Max visible pass count; tie-break: shortest attempt, then earliest."""
    return min(task["attempts"],
               key=lambda a: (-a["visible_pass"], a["length"],
                              task["attempts"].index(a)))


def visible_then_most_confident(task):
    """Max visible pass count; tie-break: highest self-reported confidence,
    then earliest."""
    return min(task["attempts"],
               key=lambda a: (-a["visible_pass"], -a["confidence"],
                              task["attempts"].index(a)))


def make_random_rule(seed=RANDOM_SEED):
    """Random pick with a fixed seed (reproducible 'no-skill' control)."""
    def rule(task, _rng=random.Random(seed)):
        return _rng.choice(task["attempts"])
    return rule


def oracle(task):
    """Upper bound: picks a truly-correct attempt when one exists, else
    attempt 0. Uses hidden ground truth — not a deployable rule."""
    for a in task["attempts"]:
        if a["truly_correct"]:
            return a
    return task["attempts"][0]


def all_rules():
    """Ordered dict of rule name -> callable(task) -> attempt."""
    return {
        "first_attempt": first_attempt,
        "visible_then_shortest": visible_then_shortest,
        "visible_then_most_confident": visible_then_most_confident,
        "random_fixed_seed": make_random_rule(),
        "oracle": oracle,
    }
