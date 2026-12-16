# ADR 0001: Distribute as plugin, Copier template and reusable workflow

Date: 2026-12-16. Status: accepted (Tim).

## Context

The harness has an agent layer (skills, subagents, hooks) and a repo layer (CI, pre-commit,
lint and type settings, CODEOWNERS). Consumers include an existing repo
(sgm-personal-trainer), and every consumer must be able to upgrade.

## Decision

- Agent layer as a Claude Code plugin: one-command install and update; its hooks live
  outside the consumer repo, so the agent cannot edit them.
- Repo layer as a Copier template: works on existing repos; `copier update` pulls later
  versions.
- CI gates as a reusable GitHub workflow that consumers call.

## Consequences

Three mechanisms to maintain, each with one job. A plain GitHub template was rejected:
it only helps new repos and has no upgrade path.
