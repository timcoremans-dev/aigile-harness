"""Shared helpers for the AIgile Harness hooks. Standard library only."""

from __future__ import annotations

import json
import os
import sys
import tomllib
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


def settings(project: Path) -> dict:
    path = project / ".aigile" / "config.toml"
    found = tomllib.loads(path.read_text()).get("project", {}) if path.exists() else {}
    return {**DEFAULTS, **found}


def deny(reason: str) -> None:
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


def relative(project: Path, file_path: str) -> str:
    try:
        return Path(file_path).resolve().relative_to(project.resolve()).as_posix()
    except ValueError:
        return file_path
