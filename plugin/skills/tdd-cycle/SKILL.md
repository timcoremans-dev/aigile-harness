---
name: tdd-cycle
description: Implement a story test-first, one red-green-refactor cycle at a time, driven by its @wip scenarios, so that the Probity TDD gate and the red-run evidence check pass. Use when implementing a story, fixing a bug, or when asked to do TDD.
---

# The TDD cycle

The harness blocks production edits without a failing test (Probity, live in the
session) and fails a PR whose red-run log shows no changed test that went red, then
green (`.aigile/tdd-log.jsonl`, written by the pytest plugin). Work so both are true.

## Outer loop: the scenario

Precondition: the PO approved the story's Gherkin (`gherkin_approved_by` in its example
map). Without it, removing `@wip` is blocked: go back to `gherkin-from-map`.


1. Pick one `@wip` scenario of the story. Remove its `@wip` and run it: it must fail.
2. Drive it green with inner loops. Then the next scenario.

## Inner loop: one unit test at a time

1. **Red.** Write **one** test, in one write. Run it with pytest.
   - If it fails on an import or attribute error, write the smallest stub (a function
     that returns `None`) and run again until it fails on an **assertion**. Only an
     assertion failure counts as red.
2. **Green.** Write the minimum production code for that test. Run the tests.
3. **Refactor** on green, test and production code, in small steps, running the tests
   after each.

## Never

- Edit production code through the shell (`sed`, `cat >`, `python -c`): it is blocked
  and bypasses the TDD gate.
- Skip, xfail, `noqa` or `type: ignore` without a reason on the same line.
- Weaken an assertion or delete a test to get green.
- Commit without the updated `.aigile/tdd-log.jsonl`.

If the TDD gate blocks a step you believe is right, stop and tell the human which step
and why; a human decides on an override. On the PR, an override is an entry in
`.aigile/overrides.toml` (see AIGILE.md, "Escape hatch"): draft it for the human with
the gate, the finding and a one-line reason, but never write that file yourself.
