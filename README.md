# best-of-n-selection-eval-kit

**Generating N attempts is the easy part of a coding-agent pipeline. Picking the one attempt that actually works is the part nobody measures. This kit measures it: four pre-declared selection rules pick one attempt per task, and every pick is scored against an oracle that knows which attempts pass the hidden tests. Pure Python stdlib, deterministic, offline.**

Best-of-N only helps if the selector can tell a good attempt from a plausible one. The tests a selector is allowed to see (visible tests) are exactly the tests an attempt can overfit — so the interesting numbers are how often each rule's pick survives tests it never saw, and how often the obvious rule (pick the visible-test winner) is fooled.

## What it proves

- **Selection is a measurable stage, not a hope:** each rule's selection accuracy is reported against the oracle ceiling, so a weak selector is visible as a gap, not hidden inside an end-to-end score.
- **Visible tests are a biased signal, quantified:** the visible-vs-hidden disagreement rate counts exactly how often trusting visible tests picks an attempt that fails hidden tests.
- **Rules are pre-declared, not tuned:** all four rules, their tie-breaks, and the majority-vote agreement rule are fixed in code before the golden set is scored — nothing is fitted to the results below.

## The four selection rules (pre-declared)

| Rule | Definition |
|---|---|
| `first` | Pick attempt index 0. The no-effort baseline. |
| `seeded_random` | Pick `random.Random(42 + task_index).randrange(N)`. Per-task seeding makes the pick reproducible and independent of evaluation order. |
| `visible_tests_best` | Pick the attempt with the highest visible-test score; ties break to the earliest attempt. |
| `majority_vote` | Pick the earliest attempt of the largest agreeing group; group ties break to the group whose first occurrence is earliest. |

**Declared agreement rule for majority vote:** two attempts "agree" if and only if their **output strings are identical** — exact string equality, no normalisation, no fuzzy matching. Majority vote is defined entirely by this rule (see `agree()` in `selectors.py`).

The **oracle** is not a deployable rule: it reads the hidden outcomes and picks the first attempt that passes the hidden tests, or nothing when no attempt does. Its accuracy is the ceiling — the fraction of tasks where a correct pick exists at all.

## Results (real numbers from `python3 run_evals.py`)

12 tasks, 4 attempts each (48 attempts), seed 42. **Oracle ceiling: 0.9167** (11 of 12 tasks contain a hidden-passing attempt; `t05_no_correct_attempt` contains none, so no rule can score there).

| Rule | Correct picks | Selection accuracy | Wasted compute |
|---|---|---|---|
| `first` | 4 / 12 | 0.3333 | 0.75 |
| `seeded_random` | 6 / 12 | 0.5000 | 0.75 |
| `visible_tests_best` | 5 / 12 | 0.4167 | 0.75 |
| `majority_vote` | 5 / 12 | 0.4167 | 0.75 |

**Visible-vs-hidden disagreement rate: 0.5833** — on 7 of 12 tasks, the visible-tests-best pick fails the hidden tests (`t02`, `t03`, `t05`, `t07`, `t08`, `t09`, `t12`). Read that plainly: on this planted set, the rule most teams would ship by default is fooled more often than not, and a seeded coin flip outscores it. That is a property of the planted fixtures (see honest limits), but the mechanism is real — visible winners include an overfit attempt with full visible marks, a flashy outlier above a correct majority, and a task where visible scores rank a correct attempt last-but-one. Majority vote rescues the shared-correct tasks (`t03`, `t12`) and is itself sunk by a common failure mode (`t04`), where three attempts agree on the same wrong output.

## How it works

1. **Golden tasks** (`fixtures.py`, in the fixture style of `agent-work-verification-kit`): 12 scripted tasks, each with 4 candidate attempts stored as plain data — an output string plus planted visible-test scores and a planted hidden-test outcome. Attempts can be materialised as plain files (`prompt.txt`, `attempts/attempt_XX.txt`, `outcomes.json`) with `build_task()` — never git worktrees.
2. **Selection** (`selectors.py`): each rule picks one index per task. No rule except the oracle ever reads a hidden outcome.
3. **Scoring** (`evals.py` / `run_evals.py`): a pick is correct iff the picked attempt passes the hidden tests. The report (`eval_report.json`) is byte-stable across runs — fixed seed, sorted keys, no timestamps.

## Boundary: how this differs from sibling kits

- **`repeated-run-consistency-eval-kit`** measures whether repeated runs of the same agent on the same question agree with each other over time. This kit takes the N attempts as already generated and measures the *selection* step: given these attempts for one task, which one do you ship? Different stage, different question — consistency upstream, selection here.
- **`agent-work-verification-kit`** verifies what an agent *claimed* it did against repo state. This kit verifies what a *selector* picked against hidden-test ground truth.

## POC framing

In a customer POC, an FDE would wire this behind the customer's best-of-N agent: log every attempt with its visible-test scores, hold out a hidden test suite the agent never sees, and score the customer's actual selection rule (reranker, judge model, or "first passing") against the oracle ceiling before anyone argues about generating more attempts. If the gap is in selection, the fix is a better selector or better visible tests — not a bigger N.

## Honest limits

- **Synthetic, planted, small:** 12 hand-built tasks with 4 attempts each. The disagreement rate is deliberately adversarial — the fixtures plant overfitting and common failure modes at a density real traffic may not have. The kit validates the measurement, not a universal rate.
- **Hidden outcomes are binary and given:** real hidden suites are partial, flaky, and expensive; a single `hidden_passed` flag per attempt is a simplification.
- **Agreement is exact string equality, by declaration:** real candidate solutions that differ in whitespace or formatting count as disagreeing here. That is a stated, testable choice — a production selector would need a declared equivalence (canonicalisation, test-equivalence, or execution) instead, and the headline numbers would change with it.
- **The seeded-random result is one seed:** it outscoring visible-best on 12 tasks is a warning about the visible signal, not evidence that random selection is good — a different seed moves it.
- No network, no LLM calls, no real agent is run or observed; candidate attempts are scripted data.

## Run it

```bash
python3 demo.py            # score all 12 golden tasks with every rule, one line each
python3 run_evals.py       # writes eval_report.json (byte-stable), prints headline metrics
python3 -m unittest discover -s tests -v   # 30 tests, stdlib unittest
python3 -m best_of_n_selection_eval_kit.cli show t02_visible_overfit   # one task's picks per rule
```

No dependencies beyond Python 3.10+ standard library. All fixtures are synthetic; plug in your own tasks by supplying the same attempt shape (output string, visible score, hidden outcome).

## Layout

```
best_of_n_selection_eval_kit/  fixtures (12 scripted tasks), selectors (4 rules + oracle), evals, cli
tests/test_kit.py              unittest suite (30 tests)
demo.py  run_evals.py          demo + eval entry points
eval_report.json               generated by run_evals.py (git-ignored)
```

## License

MIT — see `LICENSE`.
