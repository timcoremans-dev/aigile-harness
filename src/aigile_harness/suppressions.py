"""The suppression gate: silencing a check or deleting a test needs a stated reason."""

from __future__ import annotations

import re
from dataclasses import dataclass

from aigile_harness.diff import FileDiff

_SUPPRESSIONS = [
    re.compile(r"#\s*noqa\b.*"),
    re.compile(r"#\s*type:\s*ignore\b.*"),
    re.compile(r"#\s*pragma:\s*no cover\b.*"),
    re.compile(r"@pytest\.mark\.(skip|skipif|xfail)\b.*"),
    re.compile(r"\bpytest\.(skip|xfail)\(.*"),
]
_TEST = re.compile(r"^\s*(?:async\s+)?def\s+(test_\w+)\s*\(")


@dataclass
class Finding:
    gate: str
    subject: str
    message: str


def _has_reason(text: str) -> bool:
    return "reason" in text


def find_suppressions(diffs: list[FileDiff]) -> list[Finding]:
    findings = []
    for d in diffs:
        if not d.path.endswith(".py"):
            continue
        for number, text in d.added:
            for pattern in _SUPPRESSIONS:
                if (m := pattern.search(text)) and not _has_reason(text):
                    subject = f"{d.path}:{number}"
                    findings.append(
                        Finding(
                            "suppressions", subject, f"{subject}: suppression without a reason: {m.group(0).strip()}"
                        )
                    )
                    break
    added_tests = {m.group(1) for d in diffs for _, t in d.added if (m := _TEST.match(t))}
    for d in diffs:
        for _, text in d.removed:
            if (m := _TEST.match(text)) and m.group(1) not in added_tests:
                subject = f"{d.path}::{m.group(1)}"
                findings.append(Finding("suppressions", subject, f"{d.path}: test deleted: {m.group(1)}"))
    return findings
