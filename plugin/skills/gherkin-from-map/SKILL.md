---
name: gherkin-from-map
description: Turn an approved example map into Gherkin scenarios in the living specification, one scenario per green example, then have them reviewed and approved by the PO. Use after example mapping, or when asked to write or update the Gherkin for a story.
---

# Gherkin from an example map

Preconditions (the Gherkin gate enforces them): `examples/<KEY>-<n>.md` exists, has
`status: approved` with a named `approved_by`, and no open red questions.

1. **Search first.** Grep the features folder for scenarios that already cover these
   rules. Feature files are a living specification by capability
   (`features/<capability>/<behaviour>.feature`), never by story.
   - Changed behaviour: edit the existing scenario. Retired behaviour: delete it.
   - New behaviour: add it to the matching capability file.
2. **One rule, one `Rule:` block. One green example, at least one scenario.** Use
   `Scenario Outline` with `Examples` for ranges and thresholds.
3. **Tags on each added or changed Scenario or Rule:** `@<KEY>-<n>`, `@wip` (not built
   yet), and one `@ex-<KEY>-<n>-R<r>-E<e>` per example it covers. Keep the story tags of
   earlier stories on edited scenarios. Check coverage:
   every green example must have a scenario tagged with its ID.
4. **Style.** Domain language from the map, behaviour only: no UI widgets, endpoints,
   tables or class names; observable `Then` steps; current behaviour, never history.
5. **Review.** Call the `gherkin-reviewer` subagent with the story key and the changed
   files. Apply the findings you agree with; list the rejected ones and why.
6. **Approval.** Show the PO the diff of the feature files. Only an explicit "approve"
   counts. Record it as `gherkin_approved_by: <their name>` in the map's front matter;
   until then no scenario may lose its `@wip` (the Gherkin gate blocks it). Then commit only the feature files and the map as
   `docs(<KEY>-<n>): acceptance scenarios for …` on its own branch and PR, so `main`
   always holds the full agreed specification.
