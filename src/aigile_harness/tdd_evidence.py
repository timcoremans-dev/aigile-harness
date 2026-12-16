"""Red-run evidence for the TDD gate.

The pytest plugin appends one line per test run to `.aigile/tdd-log.jsonl`. The log is
committed with the change, and the PR check reads it: a PR that changes production code
must show a changed test that failed on an assertion and passed in a later run, and its
last run must be green. This is evidence of test-first work, not proof.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import pytest

LOG = Path(".aigile") / "tdd-log.jsonl"


@dataclass
class Run:
    at: str
    failed: list[str] = field(default_factory=list)  # assertion failures: a real red
    passed: list[str] = field(default_factory=list)
    errored: list[str] = field(default_factory=list)  # setup, import and other errors
    branch: str = ""  # the branch the run was on, so metrics can count runs per story


def check_evidence(runs: list[Run], changed_tests: set[str], changed_src: bool) -> list[str]:
    """Problems with the evidence for a change; an empty list means the gate passes."""
    if not changed_src:
        return []
    if not runs:
        return ["No recorded test runs: run the tests through pytest so the red run is recorded."]
    last = runs[-1]
    if last.failed or last.errored:
        return ["The last recorded run is not green: " + ", ".join(last.failed + last.errored)]
    if not any(
        _went_red_then_green(test, runs[i + 1 :])
        for i, r in enumerate(runs)
        for test in r.failed
        if _file(test) in changed_tests
    ):
        return ["No red run: no changed test failed before it passed."]
    return []


def red_then_green(runs: list[Run], changed_tests: set[str]) -> list[str]:
    """Changed tests that failed on an assertion and passed in a later run."""
    found = []
    for i, run in enumerate(runs):
        for test in run.failed:
            if _file(test) in changed_tests and test not in found and _went_red_then_green(test, runs[i + 1 :]):
                found.append(test)
    return found


def _file(nodeid: str) -> str:
    return nodeid.split("::", 1)[0]


def _went_red_then_green(test: str, later: list[Run]) -> bool:
    return any(test in r.passed for r in later)


def read_log(path: Path = LOG) -> list[Run]:
    if not path.exists():
        return []
    return [Run(**json.loads(line)) for line in path.read_text().splitlines() if line.strip()]


# The command line check, as CI runs it

SRC_PREFIXES = ("src/",)
TEST_PREFIXES = ("tests/",)


def changed_files(repo: Path, base: str) -> list[str]:
    out = subprocess.run(
        ["git", "-C", str(repo), "diff", "--name-only", f"{base}...HEAD"], check=True, capture_output=True, text=True
    ).stdout
    return [line for line in out.splitlines() if line]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the red-run evidence of a branch.")
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--repo", default=".")
    args = parser.parse_args(argv)
    repo = Path(args.repo)
    changed = changed_files(repo, args.base)
    problems = check_evidence(
        read_log(repo / LOG),
        changed_tests={f for f in changed if f.startswith(TEST_PREFIXES)},
        changed_src=any(f.startswith(SRC_PREFIXES) for f in changed),
    )
    for problem in problems:
        print(f"TDD evidence: {problem}")
    if not problems:
        print("TDD evidence: OK")
    return 1 if problems else 0


# The pytest plugin


def _current_branch(root: Path) -> str:
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True, timeout=5
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return out.stdout.strip() if out.returncode == 0 else ""


class _Recorder:
    def __init__(self, root: Path) -> None:
        self.run = Run(at=datetime.now(UTC).isoformat(timespec="seconds"), branch=_current_branch(root))

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        if report.passed and report.when == "call":
            self.run.passed.append(report.nodeid)
        elif report.failed:
            red = report.when == "call" and _is_assertion(report)
            (self.run.failed if red else self.run.errored).append(report.nodeid)

    def pytest_sessionfinish(self, session: pytest.Session) -> None:
        path = Path(session.config.rootpath) / LOG
        path.parent.mkdir(exist_ok=True)
        with path.open("a") as log:
            log.write(json.dumps(asdict(self.run)) + "\n")


def _is_assertion(report: pytest.TestReport) -> bool:
    return bool(getattr(report, "aigile_assertion", False))


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[None]):  # type: ignore[no-untyped-def]  # reason: pytest hook wrapper
    report = yield
    report.aigile_assertion = call.excinfo is not None and call.excinfo.errisinstance(AssertionError)
    return report


def pytest_configure(config: pytest.Config) -> None:
    if not hasattr(config, "workerinput"):  # once per session, also under xdist
        config.pluginmanager.register(_Recorder(Path(config.rootpath)), "aigile-tdd-recorder")


if __name__ == "__main__":
    sys.exit(main())
