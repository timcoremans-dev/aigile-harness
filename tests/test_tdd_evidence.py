"""The red-run evidence: what the pytest plugin records and what the PR check accepts."""

import json

from aigile_harness.tdd_evidence import Run, check_evidence

pytest_plugins = ["pytester"]


def run(at, failed=(), passed=(), errored=()):
    return Run(at=at, failed=list(failed), passed=list(passed), errored=list(errored))


T = "tests/test_cart.py::test_total"


# The PR check


def test_a_pr_without_production_changes_needs_no_evidence():
    assert check_evidence([], changed_tests=set(), changed_src=False) == []


def test_production_changes_without_any_recorded_run_are_rejected():
    assert check_evidence([], changed_tests={"tests/test_cart.py"}, changed_src=True) == [
        "No recorded test runs: run the tests through pytest so the red run is recorded."
    ]


def test_a_red_run_on_a_changed_test_that_later_passes_is_evidence():
    runs = [run("1", failed=[T]), run("2", passed=[T])]
    assert check_evidence(runs, changed_tests={"tests/test_cart.py"}, changed_src=True) == []


def test_a_test_that_never_failed_is_no_evidence():
    runs = [run("1", passed=[T])]
    problems = check_evidence(runs, changed_tests={"tests/test_cart.py"}, changed_src=True)
    assert problems == ["No red run: no changed test failed before it passed."]


def test_a_failure_in_a_test_the_pr_did_not_change_is_no_evidence():
    runs = [run("1", failed=["tests/test_other.py::test_x"]), run("2", passed=["tests/test_other.py::test_x"])]
    problems = check_evidence(runs, changed_tests={"tests/test_cart.py"}, changed_src=True)
    assert problems == ["No red run: no changed test failed before it passed."]


def test_an_import_or_setup_error_is_not_a_red_run():
    runs = [run("1", errored=[T]), run("2", passed=[T])]
    problems = check_evidence(runs, changed_tests={"tests/test_cart.py"}, changed_src=True)
    assert problems == ["No red run: no changed test failed before it passed."]


def test_the_last_run_must_be_green():
    runs = [run("1", failed=[T]), run("2", passed=[T], failed=["tests/test_cart.py::test_empty"])]
    problems = check_evidence(runs, changed_tests={"tests/test_cart.py"}, changed_src=True)
    assert problems == ["The last recorded run is not green: tests/test_cart.py::test_empty"]


# The pytest plugin


def log_lines(pytester):
    return [json.loads(line) for line in (pytester.path / ".aigile" / "tdd-log.jsonl").read_text().splitlines()]


def test_the_plugin_records_an_assertion_failure_as_red(pytester):
    pytester.makepyfile(test_cart="def test_total():\n    assert 1 == 2\n")
    pytester.runpytest()
    [entry] = log_lines(pytester)
    assert entry["failed"] == ["test_cart.py::test_total"]
    assert entry["errored"] == []


def test_the_plugin_records_an_import_error_as_errored_not_red(pytester):
    pytester.makepyfile(test_cart="def test_total():\n    from cart import total\n")
    pytester.runpytest()
    [entry] = log_lines(pytester)
    assert entry["failed"] == []
    assert entry["errored"] == ["test_cart.py::test_total"]


def test_the_plugin_appends_one_line_per_run(pytester):
    pytester.makepyfile(test_cart="def test_total():\n    assert True\n")
    pytester.runpytest()
    pytester.runpytest()
    entries = log_lines(pytester)
    assert [e["passed"] for e in entries] == [["test_cart.py::test_total"]] * 2


# The command line check, as CI runs it


def git(repo, *args):
    import subprocess

    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def make_repo(tmp_path, log_lines_):
    from pathlib import Path

    repo = Path(tmp_path)
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.email", "t@example.com")
    git(repo, "config", "user.name", "t")
    (repo / "README.md").write_text("x\n")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "base")
    git(repo, "switch", "-qc", "feature")
    (repo / "src").mkdir()
    (repo / "src" / "cart.py").write_text("def total(): return 0\n")
    (repo / "tests").mkdir()
    (repo / "tests" / "test_cart.py").write_text("def test_total(): pass\n")
    (repo / ".aigile").mkdir()
    (repo / ".aigile" / "tdd-log.jsonl").write_text("".join(json.dumps(line) + "\n" for line in log_lines_))
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "feat")
    return repo


def test_the_check_passes_a_branch_with_a_red_then_green_run(tmp_path, capsys):
    from aigile_harness.tdd_evidence import main

    repo = make_repo(tmp_path, [{"at": "1", "failed": [T]}, {"at": "2", "passed": [T]}])
    assert main(["--base", "main", "--repo", str(repo)]) == 0
    assert "TDD evidence: OK" in capsys.readouterr().out


def test_the_check_fails_a_branch_without_a_red_run(tmp_path, capsys):
    from aigile_harness.tdd_evidence import main

    repo = make_repo(tmp_path, [{"at": "1", "passed": [T]}])
    assert main(["--base", "main", "--repo", str(repo)]) == 1
    assert "No red run" in capsys.readouterr().out
