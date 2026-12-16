# AIgile Harness

Guardrails for agile teams that build software with agentic AI. The harness makes an AI
agent follow the team's practices by default: example mapping, BDD, TDD, linters and
quality gates. Practices that matter are enforced by gates the agent cannot skip.

Status: **v0, under construction.** The agreed solution definition is the source of
truth for scope.

## Two layers

| Layer | What it is |
| --- | --- |
| Model | Practices, flow, gates, roles and the enforcement matrix, independent of any AI tool ([docs/model.md](docs/model.md)) |
| Reference implementation | Claude Code plugin + Copier template + reusable GitHub workflow, for Python (pytest, pytest-bdd) |

## Distribution ([ADR 0001](docs/adr/0001-distribution.md))

- **Agent layer** (skills, subagents, hooks): a Claude Code plugin.
- **Repo layer** (pre-commit, lint and type settings, CODEOWNERS, folders): a Copier template, which also applies to existing repos and updates with `copier update`.
- **CI gates and the quality report:** a reusable GitHub workflow in this repo.

## What exists so far

- `src/aigile_harness/tdd_evidence.py`: the red-run evidence for the TDD gate. A pytest
  plugin records every run in `.aigile/tdd-log.jsonl`; `python -m aigile_harness.tdd_evidence --base origin/main`
  fails a branch that changes `src/` without a changed test that went red, then green.
- `templates/probity/probity.config.ts`: the agent-side rules (tamper protection,
  suppression gate, no shell edits of production code, TDD) for [Probity](https://github.com/nizos/probity).
- [docs/spikes/0001-tdd-gate.md](docs/spikes/0001-tdd-gate.md): the TDD gate spike.

## Develop

```bash
uv venv .venv && uv pip install --python .venv/bin/python -e .
.venv/bin/python -m pytest -q
```
