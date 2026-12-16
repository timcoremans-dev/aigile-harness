---
name: learning-loop
description: Turn an escaped bug, an incident or a retrospective finding into a lasting change to the harness, a rule, a check or a scenario, so the same miss cannot happen again. Use when a bug reached main or production, after a retro, or when asked "how do we stop this happening again".
---

# Learning loop

Every miss becomes a gate, a rule or a scenario. A lesson that only lives in a chat or a
retro board is lost.

1. **State the miss in one sentence**, with evidence: the bug report, the failing input,
   the commit or PR that let it through. Ask the human for anything you don't know; never
   guess the cause.
2. **Find the stage that should have caught it**, using the flow in AIGILE.md:

   | Missed at | Typical gap | Typical fix |
   | --- | --- | --- |
   | Example mapping | A rule or edge case nobody asked about | New example on the story's map, or a new story |
   | Gherkin | Example existed, scenario did not cover it | Add or correct the scenario |
   | TDD | Scenario green, unit behaviour untested | A failing unit test first, then the fix |
   | Lint, types | A class of error a tool can catch | A new lint rule or stricter type setting |
   | Architecture | A forbidden dependency | An import-linter contract |
   | Review | The reviewer had no rule to apply | A line in the reviewer's checklist |
   | Working agreement | People or agents did something the team rejects | A rule in AIGILE.md |

3. **Choose the strongest fix that is cheap enough.** Prefer, in order: an automated gate,
   then a scenario or test, then a reviewer rule, then a written rule. Say why you did not
   pick a stronger one.
4. **Make the change through the normal flow.**
   - A scenario or test: run example mapping for the bug (the human is PO), then
     gherkin-from-map and tdd-cycle. The new scenario fails first; that red run is the
     proof the loop is closed.
   - Gate configuration (lint rules, `probity.config.ts`, `.aigile/config.toml`, CI) is
     human-owned: write the proposed change and the reason, and let the human apply it.
5. **Log it** in `docs/learnings.md`, newest first, one entry per miss:

   ```markdown
   ## 2026-12-16: <the miss, one line>

   - Evidence: <issue, PR or commit>
   - Should have been caught at: <stage>
   - Change: <gate, rule or scenario added>, in <PR or commit>
   - Status: proposed | done
   ```

6. In a retro, read the log back: entries that stay `proposed` are the team's open debt.
