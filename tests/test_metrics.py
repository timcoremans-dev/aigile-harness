"""Harness metrics per story: answers "does it slow us down?" with data from the repo itself."""

import json
import subprocess
from pathlib import Path

from aigile_harness.metrics import collect, metrics_report


def git(repo, *args, env=None):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=env)


def commit(repo: Path, message: str, date: str) -> None:
    import os

    env = {**os.environ, "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date}
    git(repo, "commit", "-q", "--allow-empty", "-m", message, env=env)


def make_repo(tmp_path: Path) -> Path:
    repo = tmp_path
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.email", "t@example.com")
    git(repo, "config", "user.name", "t")
    commit(repo, "docs(CART-1): acceptance scenarios", "2026-12-01T10:00:00+01:00")
    commit(repo, "feat(CART-1): discount", "2026-12-03T10:00:00+01:00")
    commit(repo, "chore: tidy", "2026-12-04T10:00:00+01:00")
    (repo / ".aigile").mkdir()
    runs = [
        {"at": "1", "failed": ["t::a"], "branch": "feat/CART-1-discount"},
        {"at": "2", "passed": ["t::a"], "branch": "feat/CART-1-discount"},
        {"at": "3", "passed": ["t::b"], "branch": "main"},
    ]
    (repo / ".aigile/tdd-log.jsonl").write_text("".join(json.dumps(r) + "\n" for r in runs))
    blocks = [
        {"at": "1", "gate": "probity", "reason": "no failing test", "branch": "feat/CART-1-discount"},
        {"at": "2", "gate": "gherkin", "reason": "open question", "branch": "docs/CART-1-map"},
    ]
    (repo / ".aigile/gate-log.jsonl").write_text("".join(json.dumps(b) + "\n" for b in blocks))
    (repo / ".aigile/overrides.toml").write_text(
        '[[override]]\ngate = "tdd-evidence"\nstory = "CART-1"\nreason = "hotfix"\napproved_by = "Tim"\n'
    )
    return repo


def test_metrics_are_counted_per_story(tmp_path):
    [cart] = collect(make_repo(tmp_path))
    assert (cart.story, cart.test_runs, cart.red_runs, cart.gate_blocks, cart.overrides) == ("CART-1", 2, 1, 2, 1)
    assert cart.lead_time_days == 2.0


def test_the_report_is_a_markdown_table(tmp_path):
    report = metrics_report(make_repo(tmp_path))
    assert "| Story | Lead time (days) | Test runs | Red runs | Gate blocks | Overrides |" in report
    assert "| CART-1 | 2.0 | 2 | 1 | 2 | 1 |" in report
