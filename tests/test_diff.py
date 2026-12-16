"""Reading a branch's diff: which lines each file adds and removes."""

from aigile_harness.diff import parse_unified_diff

DIFF = """diff --git a/src/a.py b/src/a.py
index 1..2 100644
--- a/src/a.py
+++ b/src/a.py
@@ -3,2 +3,2 @@ def f():
-    return 1
-    # old
+    return 2  # noqa
+    # new
@@ -10,0 +11 @@
+x = 1
diff --git a/tests/test_old.py b/tests/test_old.py
deleted file mode 100644
--- a/tests/test_old.py
+++ /dev/null
@@ -1,2 +0,0 @@
-def test_x():
-    assert True
"""


def test_added_and_removed_lines_carry_their_line_numbers():
    a, _old = parse_unified_diff(DIFF)
    assert a.path == "src/a.py"
    assert a.added == [(3, "    return 2  # noqa"), (4, "    # new"), (11, "x = 1")]
    assert a.removed == [(3, "    return 1"), (4, "    # old")]


def test_a_deleted_file_keeps_its_old_path():
    _, old = parse_unified_diff(DIFF)
    assert old.path == "tests/test_old.py"
    assert old.removed[0] == (1, "def test_x():")
