#!/bin/sh
# PreToolUse: the project's Probity rules (tamper protection, suppressions, shell writes, TDD).
# Only where the project has a probity.config.ts (added by the AIgile Copier template);
# elsewhere Probity would fail closed and block every write.
# Probity's answer passes through unchanged; a deny is also written to .aigile/gate-log.jsonl.
if [ -f "${CLAUDE_PROJECT_DIR:-.}/probity.config.ts" ]; then
  answer=$(npx --yes @nizos/probity@1.10.1 --agent claude-code)
  status=$?
  [ -n "$answer" ] && printf '%s\n' "$answer" | python3 "$(dirname "$0")/gate_log.py" probity
  exit $status
fi
cat >/dev/null
exit 0
