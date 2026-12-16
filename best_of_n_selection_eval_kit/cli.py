"""CLI: `demo` prints the rule table; `report` prints the full JSON report."""
import json
import sys

from .evals import build_report


def format_table(report):
    lines = [
        f"Tasks: {report['n_tasks']}  (solvable {report['n_solvable']}, "
        f"unsolvable {report['n_unsolvable']})",
        "",
        f"{'rule':<28} {'acc(all)':>9} {'acc(solvable)':>14} {'correct':>8}",
        "-" * 62,
    ]
    for name, r in report["rules"].items():
        lines.append(f"{name:<28} {r['accuracy_all']:>9.4f} "
                     f"{r['accuracy_solvable']:>14.4f} {r['correct']:>8}")
    lines += [
        "",
        f"Visible-vs-hidden disagreement: {report['disagreement_rate_all']:.2f} "
        f"of all tasks, {report['disagreement_rate_solvable']:.2f} of solvable "
        f"tasks ({len(report['disagreement_task_ids'])} tasks where the "
        "visible-test winner is not truly correct).",
        f"Planted visible-pass/hidden-fail attempts: "
        f"{len(report['visible_pass_hidden_fail_attempt_ids'])}",
    ]
    return "\n".join(lines)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv[0] if argv else "demo"
    report = build_report()
    if cmd == "demo":
        print(format_table(report))
        return 0
    if cmd == "report":
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0
    print(f"unknown command: {cmd} (use 'demo' or 'report')", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
