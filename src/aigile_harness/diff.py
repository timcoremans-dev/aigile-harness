"""A branch's diff against its base: the lines each file adds and removes."""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

_HUNK = re.compile(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@")


@dataclass
class FileDiff:
    path: str
    added: list[tuple[int, str]] = field(default_factory=list)
    removed: list[tuple[int, str]] = field(default_factory=list)


def parse_unified_diff(text: str) -> list[FileDiff]:
    files: list[FileDiff] = []
    current: FileDiff | None = None
    old_no = new_no = 0
    for line in text.splitlines():
        if line.startswith("diff --git "):
            current = FileDiff(path=line.split(" b/", 1)[-1])
            files.append(current)
        elif current is None or line.startswith("+++ ") or line.startswith("--- "):
            continue
        elif m := _HUNK.match(line):
            old_no, new_no = int(m.group(1)), int(m.group(2))
        elif line.startswith("+"):
            current.added.append((new_no, line[1:]))
            new_no += 1
        elif line.startswith("-"):
            current.removed.append((old_no, line[1:]))
            old_no += 1
        elif line.startswith(" "):
            old_no += 1
            new_no += 1
    return files


def branch_diff(repo: Path, base: str) -> list[FileDiff]:
    out = subprocess.run(
        ["git", "-C", str(repo), "diff", "--unified=0", "--no-color", f"{base}...HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return parse_unified_diff(out)
