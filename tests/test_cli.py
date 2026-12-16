"""`aigile check` and `aigile report`, as CI runs them on a branch."""

import json
import subprocess
from pathlib import Path

from aigile_harness.cli import main

T = "tests/test_cart.py::test_total"


def git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def repo_with_branch(tmp_path: Path, src: str, test: str, log: list[dict], extra: dict[str, str] | None = None) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.email", "t@example.com")
    git(repo, "config", "user.name", "t")
    (repo / "features").mkdir()
    (repo / "features/cart.feature").write_text("@CART-1 @wip @ex-CART-1-R1-E1\nScenario: total\n")
    (repo / "tests").mkdir()
    (repo / "tests/test_old.py").write_text("def test_old():\n    assert True\n")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "base")
    git(repo, "switch", "-qc", "feat/CART-1-total")
    (repo / "src").mkdir()
    (repo / "src/cart.py").write_text(src)
    (repo / "tests/test_cart.py").write_text(test)
    (repo / "features/cart.feature").write_text("@CART-1 @ex-CART-1-R1-E1\nScenario: total\n")
    (repo / ".aigile").mkdir()
    (repo / ".aigile/tdd-log.jsonl").write_text("".join(json.dumps(r) + "\n" for r in log))
    for path, text in (extra or {}).items():
        (repo / path).parent.mkdir(parents=True, exist_ok=True)
        (repo / path).write_text(text)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "feat(CART-1): total")
    return repo


RED_GREEN = [{"at": "1", "failed": [T]}, {"at": "2", "passed": [T]}]


def check(repo: Path, tmp_path: Path) -> tuple[int, dict]:
    out = tmp_path / "result.json"
    code = main(["check", "--repo", str(repo), "--base", "main", "--json", str(out)])
    return code, json.loads(out.read_text())


def test_a_clean_branch_passes_every_gate(tmp_path):
    repo = repo_with_branch(tmp_path, "def total(): return 0\n", "def test_total(): assert True\n", RED_GREEN)
    code, result = check(repo, tmp_path)
    assert code == 0
    assert result["story"] == "CART-1"
    assert {name: g["findings"] for name, g in result["gates"].items()} == {
        "suppressions": [],
        "examples": [],
        "tdd-evidence": [],
    }
    assert result["scenarios_built"] == {"CART-1": 1}


def test_a_suppression_without_a_reason_fails_the_check(tmp_path):
    repo = repo_with_branch(tmp_path, "import os  # noqa\n", "def test_total(): assert True\n", RED_GREEN)
    code, result = check(repo, tmp_path)
    assert code == 1
    assert result["gates"]["suppressions"]["findings"] == ["src/cart.py:1: suppression without a reason: # noqa"]


def test_a_branch_without_a_red_run_fails_the_check(tmp_path):
    repo = repo_with_branch(tmp_path, "x = 1\n", "def test_total(): assert True\n", [{"at": "1", "passed": [T]}])
    code, result = check(repo, tmp_path)
    assert code == 1
    assert result["gates"]["tdd-evidence"]["findings"] == ["No red run: no changed test failed before it passed."]


def test_an_override_lifts_a_gate_and_is_reported(tmp_path):
    overrides = '[[override]]\ngate = "tdd-evidence"\nreason = "hotfix for the NAS outage"\napproved_by = "Tim"\n'
    repo = repo_with_branch(
        tmp_path,
        "x = 1\n",
        "def test_total(): assert True\n",
        [{"at": "1", "passed": [T]}],
        {".aigile/overrides.toml": overrides},
    )
    code, result = check(repo, tmp_path)
    assert code == 0
    assert result["gates"]["tdd-evidence"]["overrides"] == [
        {"gate": "tdd-evidence", "match": "", "reason": "hotfix for the NAS outage", "approved_by": "Tim"}
    ]


def test_the_report_shows_every_gate_and_the_evidence(tmp_path):
    repo = repo_with_branch(tmp_path, "import os  # noqa\n", "def test_total(): assert True\n", RED_GREEN)
    _, result = check(repo, tmp_path)
    (tmp_path / "result.json").write_text(json.dumps(result))
    out = tmp_path / "report.md"
    main(
        [
            "report",
            "--result",
            str(tmp_path / "result.json"),
            "--output",
            str(out),
            "--job",
            "lint=success",
            "--job",
            "tests=failure",
            "--job",
            "mutation=skipped",
        ]
    )
    report = out.read_text()
    assert report.startswith("<!-- aigile-quality-report -->\n## AIgile quality report: CART-1")
    assert "| lint | ✅ passed |" in report
    assert "| tests | ❌ failed |" in report
    assert "| suppressions | ❌ 1 finding |" in report
    assert "src/cart.py:1: suppression without a reason: # noqa" in report
    assert "Scenarios built: 1 (CART-1)" in report
    assert "Red then green: 1 changed test" in report
