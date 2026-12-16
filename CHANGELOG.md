# Changelog

## v0.2.0 (unreleased)

- Claude Code plugin `aigile` with its marketplace: skills for example mapping, Gherkin
  from a map and the TDD cycle; persona, Gherkin-review and code-review subagents; hooks
  for Probity, the Gherkin gate, pre-commit after each edit and a session-start summary.
- Fixes from the first live run: the hooks run on Python 3.9 (macOS system Python) and
  block when a gate crashes instead of letting the write through; the tamper rule no
  longer blocks reading gate files; plural wording; the board ends with a newline; the
  template adds a `.gitignore` (kept if the project has one) and setup notes.
- Approvals: the agent records the PO's explicit approval of the map (`approved_by`)
  and of the Gherkin (`gherkin_approved_by`); git shows who approved. The Gherkin gate
  now also blocks building a scenario (removing `@wip`) before the Gherkin is approved.
- `example_map.py`: example map parsing, gates (open questions, PO approval, split
  advice, example-to-scenario coverage) and the post-it board.

## v0.1.0

- Repo layer as a Copier template: working agreements, one pre-commit runner for every
  gate (ruff, mypy, reformat-gherkin, markdownlint, gitleaks), Probity agent rules,
  CODEOWNERS for gate files, example-map scaffolding, project settings. Optional module:
  import-linter.
- Reusable CI workflow `gates.yml`: lint, tests, TDD red-run evidence, dependency audit
  (advisory).
- TDD red-run evidence: pytest plugin and PR check.
- Spike 0001: the TDD gate (Probity, live-tested).
