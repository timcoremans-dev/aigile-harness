"""The suppression gate: a new noqa, type: ignore, skip or xfail needs a reason; tests are not deleted silently."""

from aigile_harness.diff import FileDiff
from aigile_harness.suppressions import find_suppressions


def diff(path, added=(), removed=()):
    return FileDiff(path=path, added=list(added), removed=list(removed))


def messages(diffs):
    return [f.message for f in find_suppressions(diffs)]


def test_a_noqa_without_a_reason_is_a_finding():
    assert messages([diff("src/a.py", added=[(3, "import os  # noqa: F401")])]) == [
        "src/a.py:3: suppression without a reason: # noqa: F401"
    ]


def test_a_suppression_with_a_reason_is_fine():
    lines = [
        (1, "import os  # noqa: F401 reason: re-exported"),
        (2, "x = f()  # type: ignore[no-untyped-call]  # reason: untyped library"),
        (3, '@pytest.mark.skip(reason="needs the NAS")'),
        (4, '@pytest.mark.xfail(reason="known bug SGM-3", strict=True)'),
    ]
    assert messages([diff("tests/test_a.py", added=lines)]) == []


def test_type_ignore_skip_and_xfail_without_a_reason_are_findings():
    lines = [(1, "x = f()  # type: ignore"), (2, "@pytest.mark.skip"), (3, "@pytest.mark.xfail(strict=True)")]
    assert len(messages([diff("tests/test_a.py", added=lines)])) == 3


def test_only_python_files_are_checked():
    assert messages([diff("docs/how.md", added=[(1, "use # noqa to silence")])]) == []


def test_a_deleted_test_is_a_finding():
    removed = [(10, "def test_total_is_zero_for_an_empty_cart():")]
    assert messages([diff("tests/test_cart.py", removed=removed)]) == [
        "tests/test_cart.py: test deleted: test_total_is_zero_for_an_empty_cart"
    ]


def test_a_test_that_moved_or_was_renamed_in_place_is_not_deleted():
    moved = [
        diff("tests/test_cart.py", removed=[(10, "def test_total():")]),
        diff("tests/test_totals.py", added=[(1, "def test_total():")]),
    ]
    assert messages(moved) == []
