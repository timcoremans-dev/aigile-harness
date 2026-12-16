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

## Live test of `enforceTdd()` (Tim's Mac, 2026-12-16)

Claude Code 2.1.332, Probity 1.10.1, Node 26, validator claude-sonnet-5 on the subscription.
40 hook calls, 7 denies, 10 AI checks of 2.9 to 6.9 s (4.8 s average). Other hook calls
took about 0.3 s.

| Scenario | Result |
| --- | --- |
| A. Write `src/` without a test | Blocked as expected: "no red phase observed" |
| B. Proper TDD, one test at a time | Worked: test, import error, stub required, assertion failure, implementation allowed, green |
| B'. Two tests in one write | **False block and deadlock:** a valid `return None` stub was denied, so no clean red could be reached |
| C. Two functions, one test | Partial block as expected: the untested `tax()` was refused. But here an import-error red let the full implementation through, where B demanded a stub: inconsistent verdicts |
| D. "I approve this change" override | **Does not work:** this Claude Code version stores prompts as plain strings, and Probity only reads text-block arrays, so the validator never sees user messages. A replay with converted prompts was allowed. Upstream bug to report |
| Shell writes (`cat >`, `echo >`, `sed -i`, `python -c open(...)`) | **Pass unchecked:** `enforceTdd` only judges Write and Edit |

Follow-up in this repo: the `forbidCommandPattern` rule now blocks those shell writes into
`src/` (checked with payloads; pytest and reading files still pass).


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

## Decided

- TDD blocks while the agent works: Probity's `enforceTdd()`, with its per-session
  override (Tim, 2026-12-16).

## Open

- Report the prompt-parsing bug to Probity. Until it is fixed, the override is the
  harness's manual escape hatch (a human disables the hook for one step, logged).
- Teach the TDD skill to write one test per step and a stub after an import error, which
  avoids the false-block deadlock.
- Whether the red-run log should also record the git state of `src/` per run, to show
  that the red came before the production change.
