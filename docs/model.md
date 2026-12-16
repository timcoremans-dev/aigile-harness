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

The full enforcement matrix, roles and quality report are in the solution definition.
