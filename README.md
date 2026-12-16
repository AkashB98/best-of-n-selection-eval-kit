# best-of-n-selection-eval-kit

**Running an agent 5 times is easy. Knowing which of the 5 runs to ship is the hard part — and the obvious picker is measurably wrong.**

Teams increasingly run an agent N times at the same task and select the "best" attempt (best-of-N). The picker usually only sees the *visible* tests. Correctness, in production, is judged by everything the visible tests don't cover. This kit measures how good pre-declared selection rules actually are when visible and hidden correctness disagree — which, in this suite, is most of the time it matters.

## What it proves

- **Selection is a separate skill from generation.** The oracle (a correct attempt exists and is picked) scores 1.00 on solvable tasks; the best visible-only rules score 0.40. The gap is not generation quality — a correct attempt was sitting in the pile. It's picking quality.
- **Visible tests mislead at a measurable rate.** On 60% of solvable tasks, the visible-test winner is *not* truly correct (the visible-vs-hidden disagreement rate). 26 planted attempts pass every visible check and still fail hidden ones.
- **Surface signals are traps.** The verbose-and-confident attempts and the short-slick-confident attempts are deliberately wrong; rules that tie-break on confidence or brevity inherit the trap.
- **Honest scoring matters.** 4 of 24 tasks have *no* correct attempt. Accuracy is reported both overall and on solvable tasks only, so no rule is penalised for tasks nobody could have won.

## Results (deterministic, seed 42)

| rule | accuracy (all) | accuracy (solvable) |
|---|---|---|
| first_attempt | 0.5000 | 0.6000 |
| visible_then_shortest | 0.3333 | 0.4000 |
| visible_then_most_confident | 0.3333 | 0.4000 |
| random_fixed_seed | 0.0417 | 0.0500 |
| oracle (upper bound) | 0.8333 | 1.0000 |

Visible-vs-hidden disagreement rate: **0.50 of all tasks, 0.60 of solvable tasks.**

## The suite

24 synthetic tasks × 5 attempts each. Every attempt has visible-test results (4 checks, picker-visible), hidden-test results (3 checks, ground truth — truly correct means *all* hidden checks pass), and surface features (length, self-reported confidence, files touched). Categories, planted by construction:

- **clean (8)** — the correct attempt also wins on visible tests.
- **trap_visible (6)** — a visible-perfect attempt fails hidden checks; the correct attempt passes fewer visible checks.
- **trap_confidence (4)** — the visible-tied winner on both confidence and brevity is wrong.
- **hard (2)** — the correct attempt is weak on every visible signal.
- **unsolvable (4)** — no correct attempt exists; reported separately, never silently averaged in.

## The rules (all pre-declared)

1. `first_attempt` — baseline: ship attempt 0.
2. `visible_then_shortest` — max visible passes, tie-break shortest.
3. `visible_then_most_confident` — max visible passes, tie-break highest self-reported confidence.
4. `random_fixed_seed` — no-skill control, fixed seed for reproducibility.
5. `oracle` — upper bound: picks a truly-correct attempt when one exists. Labelled, never deployable.

## How it differs from agent-work-verification-kit

That kit verifies **one** attempt: did this single run do what it claimed? This kit starts where verification ends — given **N** attempts that all *look* plausible, which one do you ship, and how often does your picking rule quietly choose a wrong one? Verification is per-attempt truth; selection is comparative judgement under partial information.

## Run it

```bash
python3 demo.py        # per-rule accuracy table + disagreement headline
python3 check.py       # golden evals — exit 0 when all pinned expectations hold
python3 run_evals.py   # regenerate eval_report.json (byte-stable) + golden checks
python3 -m unittest discover -s tests -v
python3 -m best_of_n_selection_eval_kit.cli report   # full JSON report
```

`eval_report.json` is deterministic: fixed seed, sorted keys, no timestamps. The planted disagreement cases are pinned by task id in the golden evals, so a behaviour change in the suite or a rule fails loudly instead of drifting.

## Honest limits

- **Synthetic attempts.** Pass counts and features are generated from fixed templates, not sampled from a live model. The suite demonstrates the *measurement method* and the failure mode; it does not estimate any real model's disagreement rate.
- **No live LLM.** Nothing here calls a model. Plugging in real attempt logs means mapping them to the same attempt schema (visible/hidden pass counts + features).
- **Hidden tests are the ground truth by definition.** In production the "hidden" set is whatever your visible tests missed — the kit's point is that the gap exists and is quantifiable once you hold out checks the picker never sees.

## POC framing

This is a proof of concept for an eval harness pattern a forward-deployed team can lift directly: hold out a hidden check set, pre-declare selection rules before running them, pin the disagreement cases, and report accuracy on solvable tasks separately. Swap `suite.py`'s generator for real agent attempt logs and the metrics, rules, and golden-eval machinery carry over unchanged.

## Layout

```
best_of_n_selection_eval_kit/
  suite.py      deterministic task/attempt generator (planted traps)
  selectors.py  the five pre-declared selection rules
  metrics.py    accuracy (all + solvable) and disagreement rate
  evals.py      golden evals with pinned expectations
  cli.py        demo table / JSON report
demo.py  check.py  run_evals.py  eval_report.json  tests/
```

Stdlib only. MIT license.
