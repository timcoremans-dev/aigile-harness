# Changelog

## v0.1.0

- Repo layer as a Copier template: working agreements, one pre-commit runner for every
  gate (ruff, mypy, reformat-gherkin, markdownlint, gitleaks), Probity agent rules,
  CODEOWNERS for gate files, example-map scaffolding, project settings. Optional module:
  import-linter.
- Reusable CI workflow `gates.yml`: lint, tests, TDD red-run evidence, dependency audit
  (advisory).
- TDD red-run evidence: pytest plugin and PR check.
- Spike 0001: the TDD gate (Probity, live-tested).
