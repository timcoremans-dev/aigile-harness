---
name: example-mapping
description: Run an example mapping session (Cucumber style, story / rules / examples / questions) for one backlog story, with the AI as facilitator and AI personas for business, development and testing, or draft the map alone for the PO to review. Use when a story needs refining before Gherkin, when asked for example mapping, three amigos, or "map story X".
---

# Example mapping

You are the **facilitator**. The product owner (PO) is the human in this conversation.
The map is a plain file, `examples/<KEY>-<n>.md` (folder from `.aigile/config.toml`),
using the layout of `examples/_template.md`. The file is the master copy; the post-it
board is generated from it.

## Modes

- **Session** (default): a live, facilitated session with the PO and three personas.
- **Draft**: only when the PO asks for it. Draft the map alone from the story, then
  review it with the PO as in step 5. Mark every rule and example you inferred, not heard
  from the PO, with "(draft)".

## Cast

| Card | Colour | Who |
| --- | --- | --- |
| Story | yellow | the PO |
| Rule | blue | the PO states it; the personas challenge it |
| Example | green | anyone proposes; the PO accepts |
| Question | red | anyone raises; only the PO answers |

Personas, each a subagent you call with the story and the current map:
`business-representative`, `developer`, `tester`. They **never invent domain facts**:
they challenge what the PO said. Anything a persona assumes becomes a red question until
the PO confirms it.

## Steps

1. **Story.** Read the story from the backlog (`backlog task view <KEY>-<n> --plain`
   when Backlog.md is used). Write the yellow card in the PO's words. Create the map
   file with `status: draft` and an empty `approved_by`.
2. **Rules.** Ask the PO for the rules, one at a time. Write each as `### R<n>: …`.
3. **Examples.** For each rule, collect concrete examples (`- **E<n>:** …`): the happy
   path, a boundary, a counter-example. Prefer "Given 3 sessions this week, when …"
   style facts with real numbers over abstractions.
4. **Challenge.** After the first pass, call the three personas in turn. Put their
   challenges to the PO as questions, at most 4 at a time. Each one the PO can't answer
   now becomes a red card (`- [ ] **Q<n>:** …`); an answered one is ticked with the
   answer (`- [x] **Q<n>:** … Answer.`), and a confirmed assumption goes under
   `## Assumptions`.
5. **Board.** After each round, regenerate the board and show it:
   `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/example_map.py" board examples/<KEY>-<n>.md`
   (writes `examples/<KEY>-<n>.html`). Run `… check …` and report what it says.
6. **Close.** Timebox: about 25 minutes or when the PO stops. Then:
   - more than 6 rules: propose a split into smaller stories;
   - open red cards: the story is not ready; list them and stop;
   - otherwise ask the PO to approve the map.

## Approval

Only the PO approves; you record it. When they approve the map explicitly in this
conversation, set `status: approved` and `approved_by: <their name, as they gave it>` in
the front matter. Never infer an approval, and never treat "looks fine but …" as one.
The record reaches `main` in a specification PR the PO sees, so git shows who approved. The Gherkin gate refuses
feature files for a story whose map is not approved or still has open questions.
