"""`aigile`: the harness gates and the quality report, as CI runs them.

aigile check  --base origin/main --json aigile-result.json
aigile report --result aigile-result.json --job lint=success ... --output report.md
aigile metrics
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

from aigile_harness import tdd_evidence
from aigile_harness.diff import FileDiff, branch_diff
from aigile_harness.examples_gate import check_examples, project_settings
from aigile_harness.overrides import apply_overrides, read_overrides
from aigile_harness.suppressions import Finding, find_suppressions

MARKER = "<!-- aigile-quality-report -->"
_KEY = re.compile(r"\b([A-Z][A-Z0-9]*-\d+)\b")


def _branch(repo: Path) -> str:
    out = subprocess.run(["git", "-C", str(repo), "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True)
    return out.stdout.strip()


def story_key(text: str) -> str:
    m = _KEY.search(text)
    return m.group(1) if m else ""


def scenarios_built(diffs: list[FileDiff], features_dir: str) -> dict[str, int]:
    """Per story, how many scenario tag lines lost their @wip in this branch."""
    built: dict[str, int] = {}
    for d in diffs:
        if not (d.path.startswith(features_dir.rstrip("/") + "/") and d.path.endswith(".feature")):
            continue
        for _, line in d.removed:
            tags = line.split()
            if "@wip" in tags:
                for tag in tags:
                    if _KEY.fullmatch(tag.lstrip("@")):
                        built[tag.lstrip("@")] = built.get(tag.lstrip("@"), 0) + 1
    return built


def run_checks(repo: Path, base: str, story: str = "") -> dict:
    conf = project_settings(repo)
    diffs = branch_diff(repo, base)
    changed = [d.path for d in diffs]
    changed_tests = {p for p in changed if p.startswith(conf["tests_dir"].rstrip("/") + "/")}
    changed_src = any(p.startswith(conf["src_dir"].rstrip("/") + "/") for p in changed)
    runs = tdd_evidence.read_log(repo / tdd_evidence.LOG)
    tdd = [Finding("tdd-evidence", "", m) for m in tdd_evidence.check_evidence(runs, changed_tests, changed_src)]
    overrides = read_overrides(repo)
    gates = {}
    for name, findings in [
        ("suppressions", find_suppressions(diffs)),
        ("examples", check_examples(repo)),
        ("tdd-evidence", tdd),
    ]:
        remaining, used = apply_overrides(findings, overrides)
        gates[name] = {"findings": [f.message for f in remaining], "overrides": [asdict(o) for o in used]}
    return {
        "story": story or story_key(_branch(repo)),
        "gates": gates,
        "scenarios_built": scenarios_built(diffs, conf["features_dir"]),
        "red_then_green": tdd_evidence.red_then_green(runs, changed_tests),
    }


_STATUS = {"success": "✅ passed", "failure": "❌ failed", "cancelled": "⚪ cancelled", "skipped": "⚪ skipped"}


def render_report(result: dict, jobs: dict[str, str], diff_cover: dict | None = None, mutation: str = "") -> str:
    story = result.get("story") or "no story key"
    lines = [MARKER, f"## AIgile quality report: {story}", "", "| Gate | Result |", "| --- | --- |"]
    for job, status in jobs.items():
        lines.append(f"| {job} | {_STATUS.get(status, status)} |")
    for name, gate in result["gates"].items():
        n = len(gate["findings"])
        verdict = "✅ passed" if n == 0 else f"❌ {n} finding" + ("s" if n > 1 else "")
        if gate["overrides"]:
            verdict += f" (overridden: {len(gate['overrides'])})"
        lines.append(f"| {name} | {verdict} |")
    built = result.get("scenarios_built", {})
    lines += ["", "**Evidence**", ""]
    total = sum(built.values())
    lines.append(f"- Scenarios built: {total}" + (f" ({', '.join(sorted(built))})" if built else ""))
    red = result.get("red_then_green", [])
    lines.append(f"- Red then green: {len(red)} changed test" + ("s" if len(red) != 1 else ""))
    if diff_cover is not None:
        pct = diff_cover.get("total_percent_covered")
        lines.append(
            f"- Diff coverage: {pct}% of changed lines" if pct is not None else "- Diff coverage: no changed lines"
        )
    if mutation:
        lines.append(f"- Mutation testing on changed code: {mutation}")
    findings = [(n, f) for n, g in result["gates"].items() for f in g["findings"]]
    if findings:
        lines += ["", "**Findings**", ""] + [f"- {name}: {f}" for name, f in findings]
    used = [o for g in result["gates"].values() for o in g["overrides"]]
    if used:
        lines += ["", "**Overrides**", ""]
        lines += [
            f"- {o['gate']} {o['match'] or '(whole gate)'}: {o['reason']} (approved by {o['approved_by']})"
            for o in used
        ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="aigile", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    c = sub.add_parser("check", help="run the harness gates on a branch")
    c.add_argument("--repo", default=".")
    c.add_argument("--base", default="origin/main")
    c.add_argument("--story", default="", help="story key, if the branch name has none (e.g. the PR title's)")
    c.add_argument("--json", help="write the result here")
    r = sub.add_parser("report", help="render the quality report from a check result")
    r.add_argument("--result", required=True)
    r.add_argument("--job", action="append", default=[], help="name=result of another CI job")
    r.add_argument("--diff-cover", help="diff-cover JSON report")
    r.add_argument("--mutation", help="file with a one-line mutation testing summary")
    r.add_argument("--output")
    m = sub.add_parser("metrics", help="harness metrics per story from the logs in the repo")
    m.add_argument("--repo", default=".")
    args = parser.parse_args(argv)

    if args.command == "check":
        result = run_checks(Path(args.repo), args.base, args.story)
        if args.json:
            Path(args.json).write_text(json.dumps(result, indent=2))
        failed = False
        for name, gate in result["gates"].items():
            for finding in gate["findings"]:
                print(f"{name}: {finding}")
                failed = True
        print("AIgile gates: " + ("failed" if failed else "passed"))
        return 1 if failed else 0
    if args.command == "report":
        result = json.loads(Path(args.result).read_text())
        jobs = dict(j.split("=", 1) for j in args.job)
        cover = None
        if args.diff_cover and Path(args.diff_cover).exists():
            cover = json.loads(Path(args.diff_cover).read_text())
        mutation = Path(args.mutation).read_text().strip() if args.mutation and Path(args.mutation).exists() else ""
        text = render_report(result, jobs, cover, mutation)
        if args.output:
            Path(args.output).write_text(text)
        else:
            print(text)
        return 0
    from aigile_harness.metrics import metrics_report

    print(metrics_report(Path(args.repo)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
