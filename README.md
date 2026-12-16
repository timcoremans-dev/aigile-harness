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

## Install the agent layer (Claude Code plugin)

```text
/plugin install aigile --marketplace timcoremans-dev/aigile-harness
```

| Part | What it does |
| --- | --- |
| Skills | `example-mapping` (facilitated session or draft), `gherkin-from-map`, `tdd-cycle` |
| Subagents | personas `business-representative`, `developer`, `tester`; `gherkin-reviewer`; `code-reviewer` |
| Hooks | Probity rules where the project has `probity.config.ts`; the Gherkin gate (no feature file for a story whose example map is unapproved or has open questions); the project's pre-commit gates after each edit; a session-start summary of maps waiting on the PO |
| Scripts | `example_map.py`: parse a map, check its gates, draw the post-it board |

The hooks need `python3`, and for Probity `node` and `npx`. They do nothing in a project
without the repo layer.

## Apply the repo layer to a project

```bash
pipx install copier
copier copy --trust gh:timcoremans-dev/aigile-harness <project>   # new or existing repo
copier update --trust                                               # later: pull a newer harness
pre-commit install                                                  # the git hook runs the same gates
```

It adds, without touching your own files: `AIGILE.md` (working agreements, import it from
`CLAUDE.md` with `@AIGILE.md`), `.pre-commit-config.yaml` (one runner for every gate),
`ruff.toml`, `mypy.ini`, `.markdownlint-cli2.yaml`, `probity.config.ts` (agent rules),
`.github/CODEOWNERS` (gate files are human-owned), `.github/workflows/aigile-gates.yml`
(calls this repo's `gates.yml`), `examples/` (example maps) and `.aigile/config.toml`.
Optional: `.importlinter` for architecture rules.

## Releases

A release is a tag `vX.Y.Z` on `main`. `copier copy` takes the newest release, and
`copier update` moves a project to a newer one, including the version of `gates.yml` its
CI calls. Changes are listed in [CHANGELOG.md](CHANGELOG.md).

## Develop

```bash
uv venv .venv && uv pip install --python .venv/bin/python -e .
.venv/bin/python -m pytest -q
```
