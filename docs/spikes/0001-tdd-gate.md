# Spike 0001: the TDD gate

Date: 2026-12-16. Question: which mechanism enforces test-first work, for the agent while
it works and for the PR at merge?

## Candidates

| Candidate | What it is | Finding |
| --- | --- | --- |
| [TDD Guard](https://github.com/nizos/tdd-guard) | Claude Code plugin; per-framework test reporters (pytest included); an AI validator judges each edit | Its own README now points new projects to Probity. Not pursued |
| [Probity](https://github.com/nizos/probity) 1.10.1 | Rule engine on the agent's PreToolUse hook. Works with Claude Code, Codex and GitHub Copilot CLI from one config. Built-in `enforceTdd()` (AI-validated, reads the session transcript, no per-framework reporter) plus deterministic rules | Actively maintained (last commit 2026-12-06), MIT. Tried hands-on, see below |
| Our own red-run evidence | pytest plugin that logs each run to `.aigile/tdd-log.jsonl`, plus a PR check | Built and tested here (`src/aigile_harness/tdd_evidence.py`, 12 tests) |

## What was tried

Probity was installed in a scratch project with the harness rules in
`templates/probity/probity.config.ts`, and fed Claude Code PreToolUse payloads:

| Action by the agent | Result |
| --- | --- |
| Write `.github/workflows/ci.yml` | Blocked: gate configuration is human-owned |
| Write a test with `# noqa` and no reason | Blocked |
| Write `# noqa: F401 reason: re-export` | Allowed |
| Write `@pytest.mark.skip()` without `reason=` | Blocked |
| `sed -i` on a file under `src/` | Blocked: use the edit tools so the TDD gate sees it |
| Write `README.md` | Allowed |
| Write production code under `src/` (`enforceTdd`) | Blocked here because the container has no Claude login: Probity fails closed. The AI verdict itself still has to be tried in a real Claude Code session |

Each check took about 1 second.

## Findings

1. **Probity covers more than TDD.** Its deterministic rules implement tamper protection,
   the suppression gate and the shell-bypass block in about 30 lines of config. These
   need no AI call and no tokens.
2. **Probity supports the tool-agnostic story.** One config serves Claude Code, Codex and
   Copilot CLI, so the demo can say "same rules, other agent".
3. **CI cannot see the agent's session**, so Probity alone gives no evidence at merge
   time. The red-run log fills that gap: it is committed with the change and checked in
   CI. The two are complementary.
4. **Costs and risks:** Probity needs Node (a global npm install for Python projects).
   `enforceTdd` adds one AI call per production write. It fails closed, which is safe but
   blocks all production edits when the agent isn't logged in. It is young (April 2026).
   The red-run log is evidence, not proof: a test that fails for a trivial reason still
   counts.

## Recommendation

- Use **Probity** in the plugin for the agent layer: deterministic rules for tamper
  protection, suppressions and shell bypass, and `enforceTdd()` on `src/**`.
- Use **our red-run evidence** for the PR gate.
- Drop TDD Guard.

## Open

- Try `enforceTdd()` live in a Claude Code session on sgm-personal-trainer: false blocks,
  latency and token cost per story.
- The enforcement matrix says TDD *advises* while working. Probity's `enforceTdd`
  *blocks* (with a per-session override when you ask for it). Decide which.
- Whether the red-run log should also record the git state of `src/` per run, to show
  that the red came before the production change.
