"""The escape hatch: a human's documented override of a gate, for spikes and hotfixes.

Overrides live in `.aigile/overrides.toml`, which is human-owned (CODEOWNERS, and the agent
rules block edits). Each one names the gate, what it lifts, why, and who approved it; an
entry without a reason or a human doesn't count. Every override used is in the quality report.

    [[override]]
    gate = "suppressions"            # suppressions | examples | tdd-evidence
    match = "tests/test_old.py::test_x"   # leave out to lift the whole gate
    reason = "replaced by scenario @ex-SGM-12-R1-E2"
    approved_by = "Tim"
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

from aigile_harness.suppressions import Finding

PATH = Path(".aigile") / "overrides.toml"


@dataclass(frozen=True)
class Override:
    gate: str
    match: str
    reason: str
    approved_by: str


def read_overrides(repo: Path) -> list[Override]:
    path = repo / PATH
    if not path.exists():
        return []
    entries = tomllib.loads(path.read_text()).get("override", [])
    return [
        Override(e.get("gate", ""), e.get("match", ""), e.get("reason", "").strip(), e.get("approved_by", "").strip())
        for e in entries
    ]


def apply_overrides(findings: list[Finding], overrides: list[Override]) -> tuple[list[Finding], list[Override]]:
    valid = [o for o in overrides if o.reason and o.approved_by]
    remaining, used = [], []
    for finding in findings:
        hit = next((o for o in valid if o.gate == finding.gate and (not o.match or o.match == finding.subject)), None)
        if hit:
            if hit not in used:
                used.append(hit)
        else:
            remaining.append(finding)
    return remaining, used
