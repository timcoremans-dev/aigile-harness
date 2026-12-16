#!/bin/sh
# PreToolUse: the project's Probity rules (tamper protection, suppressions, shell writes, TDD).
# Only where the project has a probity.config.ts (added by the AIgile Copier template);
# elsewhere Probity would fail closed and block every write.
if [ -f "${CLAUDE_PROJECT_DIR:-.}/probity.config.ts" ]; then
  exec npx --yes @nizos/probity@1.10.1 --agent claude-code
fi
cat >/dev/null
exit 0
