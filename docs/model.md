# The AIgile model

Tool-agnostic. Every element of the reference implementation maps to one element here.

## Flow per story

| # | Stage | Gate to the next stage |
| --- | --- | --- |
| 1 | Story in the backlog | PO ranks it |
| 2 | Example mapping (story, rules, examples, questions) | No open red questions; >6 rules proposes a split; PO approves the map |
| 3 | Gherkin, the living specification | Gherkin lint green, reviewer pass, PO approves the diff |
| 4 | Plan (ADR when architecture changes) | Plan accepted |
| 5 | TDD build | Red run recorded before production changes; lint and types on each edit |
| 6 | Review by a separate AI reviewer | Findings resolved or answered |
| 7 | Merge | All required checks green; human merge only when the project requires it |

## Principles

1. Humans approve intent; the AI does the work and proves it.
2. A practice that matters is a gate, not a sentence in a prompt.
3. The agent cannot change its own gates (tamper protection) or silence them without a
   stated reason (suppression gate).
4. Every override is allowed only with a human's reason, and is logged.
5. Each escaped bug or retro finding becomes a new rule, check or scenario.


## Roles

| Role | Who | Decides | Never does |
| --- | --- | --- | --- |
| Product owner | Human | Rules, examples, Gherkin approval, priority | Write code to get a gate green |
| Facilitator | AI | Runs example mapping, asks the questions | Invent domain facts |
| Business representative | AI | Challenges the PO's rules with edge cases | Answer its own questions |
| Tester | AI | Proposes examples and the scenarios that cover them | Approve a map |
| Developer | AI | Builds test first, one scenario at a time | Edit gates, weaken a test |
| Reviewer | A separate AI | Reviews every code PR against the agreements | Review its own work |
| Gate owner | Human | Gate configuration, overrides, merges where required | Let the agent change gates |

## Artifacts

All plain files in the repository, so history and review come for free.

| Artifact | Holds | Written by | Approved by |
| --- | --- | --- | --- |
| Example map | Story, rules, examples, questions; approvals | Facilitator | PO (recorded name) |
| Living specification | Gherkin by capability, tagged with story and example ids | Tester | PO |
| Red-run log | Every test run: which tests failed, on which branch | Test runner | Nobody: it is evidence |
| Gate configuration | Lint, types, agent rules, CI | Gate owner | Code-owner review |
| Overrides | Gate, finding, reason, approver | Gate owner | Code-owner review |
| Gate log | Every block while working | Hooks | Nobody: it is evidence |
| Learnings log | Each miss and the change that closes it | Any role | Team, in the retro |

## Where each gate acts

The same rule can act at three moments. Earlier is cheaper; the PR gate is the one that
cannot be skipped.

| Practice | While the agent works | At commit | At the PR (required check) |
| --- | --- | --- | --- |
| Example mapping | No Gherkin while questions are open or the map is unapproved | | |
| BDD | No building a scenario before the PO approved the Gherkin | Gherkin lint | Every example has a scenario |
| TDD | Production code only after a failing test | | A changed test went red, then green |
| Lint, types, secrets | Findings on each edit go back to the agent | All files | All files |
| Suppressions | Need a reason on the line | | Added suppressions and deleted tests listed |
| Tamper protection | No edits to gate configuration | | Code-owner review |
| Coverage, mutation | | | Measured and reported, not blocking |
| Review | | | Separate AI reviewer; human merge if the project says so |

Overrides exist only at the PR, with a human's reason, and are listed in the quality
report. Every block and override is counted per story, next to lead time and red runs.

## Reference implementation

| Element | In this repository |
| --- | --- |
| Agent-time gates | Claude Code plugin hooks, Probity rules |
| Roles | Plugin agents and skills |
| Commit-time gates | pre-commit with ruff, mypy, reformat-gherkin, markdownlint, gitleaks |
| PR gates and quality report | Reusable GitHub workflow, `aigile check` and `aigile report` |
| Metrics | `aigile metrics` |
| Rolling out to a project | Copier template, updated with `copier update` |

Any other agent, CI system or language can implement the same model: keep the artifacts,
the moments and the rule that the agent cannot change its own gates.
