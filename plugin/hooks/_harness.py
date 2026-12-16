"""Shared helpers for the AIgile Harness hooks.

Standard library only, and Python 3.9 or later: the hooks run on whatever `python3` the
machine has, and macOS ships 3.9. A PreToolUse gate that crashes must block, not let the
write through, so every gate runs inside `gate()`.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

DEFAULTS = {
    "story_key_prefix": "",
    "src_dir": "src",
    "tests_dir": "tests",
    "features_dir": "features",
    "examples_dir": "examples",
}


def payload() -> dict:
    return json.load(sys.stdin)


def project_dir(data: dict) -> Path:
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or ".")


def _read_toml(text: str) -> dict:
    """The flat subset of TOML that .aigile/config.toml uses: [tables] of key = value."""
    try:
        import tomllib  # Python 3.11+

        return tomllib.loads(text)
    except ImportError:
        pass
    result: dict = {}
    table: dict = result
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.split(" #")[0].strip()
        if not line or line.startswith("#"):
            continue
        if m := re.fullmatch(r"\[([A-Za-z0-9_.-]+)\]", line):
            table = result.setdefault(m.group(1), {})
        elif m := re.fullmatch(r"([A-Za-z0-9_-]+)\s*=\s*(.+)", line):
            table[m.group(1)] = json.loads(m.group(2))  # strings, numbers and booleans read the same in JSON
        else:
            raise ValueError(f"config.toml line {number} is not valid: {raw!r}")
    return result


def settings(project: Path) -> dict:
    path = project / ".aigile" / "config.toml"
    found = _read_toml(path.read_text(encoding="utf-8")).get("project", {}) if path.exists() else {}
    return {**DEFAULTS, **found}


def log_block(project: Path, gate_name: str, reason: str) -> None:
    """Append a block to .aigile/gate-log.jsonl, for the harness metrics. Never blocks itself."""
    try:
        branch = subprocess.run(
            ["git", "-C", str(project), "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True
        ).stdout.strip()
        if not branch or branch == "HEAD":
            branch = subprocess.run(
                ["git", "-C", str(project), "symbolic-ref", "--short", "HEAD"], capture_output=True, text=True
            ).stdout.strip()
        entry = {
            "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),  # noqa: UP017  # reason: hooks run on Python 3.9
            "gate": gate_name,
            "reason": reason,
            "branch": branch,
        }
        log = project / ".aigile" / "gate-log.jsonl"
        log.parent.mkdir(exist_ok=True)
        with log.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    except OSError:
        traceback.print_exc(file=sys.stderr)


def deny(reason: str, project: Path | None = None, gate_name: str = "") -> None:
    if project is not None and gate_name:
        log_block(project, gate_name, reason)
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": f"AIgile Harness: {reason}",
                }
            }
        )
    )


def gate(main) -> None:  # type: ignore[no-untyped-def]  # reason: stdlib-only hook helper
    """Run a PreToolUse gate; if it crashes, block the action and say why (fail closed)."""
    try:
        main()
    except Exception as exc:
        traceback.print_exc(file=sys.stderr)
        deny(f"the gate could not run ({type(exc).__name__}: {exc}). Ask a human to fix the harness setup.")


def relative(project: Path, file_path: str) -> str:
    try:
        return Path(file_path).resolve().relative_to(project.resolve()).as_posix()
    except ValueError:
        return file_path
