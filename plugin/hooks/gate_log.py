"""Pass a gate's PreToolUse answer through unchanged, and log it if it is a deny.

Used for gates that are not ours (Probity): `probity ... | python3 gate_log.py probity`.
"""

from __future__ import annotations

import json
import sys

from _harness import log_block, project_dir


def main() -> None:
    gate_name = sys.argv[1] if len(sys.argv) > 1 else "unknown"
    out = sys.stdin.read()
    sys.stdout.write(out)
    try:
        answer = json.loads(out) if out.strip() else {}
    except ValueError:
        return
    decision = answer.get("hookSpecificOutput", {}) if isinstance(answer, dict) else {}
    if decision.get("permissionDecision") == "deny":
        log_block(project_dir({}), gate_name, decision.get("permissionDecisionReason", ""))


if __name__ == "__main__":
    main()
