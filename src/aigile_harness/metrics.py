"""Harness metrics per story, from what the repo already records.

- lead time: first to last commit carrying the story key (git log);
- test runs and red runs: `.aigile/tdd-log.jsonl`, by the branch each run was on;
- gate blocks: `.aigile/gate-log.jsonl`, written by the plugin's hooks;
- overrides: `.aigile/overrides.toml`.
"""

from __future__ import annotations

import json
import re
import subprocess
import tomllib
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from aigile_harness.tdd_evidence import LOG, read_log

GATE_LOG = Path(".aigile") / "gate-log.jsonl"
_KEY = re.compile(r"\b([A-Z][A-Z0-9]*-\d+)\b")


@dataclass
class StoryMetrics:
    story: str
    lead_time_days: float | None = None
    test_runs: int = 0
    red_runs: int = 0
    gate_blocks: int = 0
    overrides: int = 0


def _key(text: str) -> str:
    m = _KEY.search(text)
    return m.group(1) if m else ""


def collect(repo: Path) -> list[StoryMetrics]:
    stories: dict[str, StoryMetrics] = {}

    def story(key: str) -> StoryMetrics:
        return stories.setdefault(key, StoryMetrics(key))

    log = subprocess.run(
        ["git", "-C", str(repo), "log", "--format=%cI%x09%s"], capture_output=True, text=True, check=True
    ).stdout
    dates: dict[str, list[datetime]] = {}
    for line in log.splitlines():
        when, _, subject = line.partition("\t")
        if key := _key(subject):
            dates.setdefault(key, []).append(datetime.fromisoformat(when))
    for key, seen in dates.items():
        story(key).lead_time_days = round((max(seen) - min(seen)).total_seconds() / 86400, 1)
    for run in read_log(repo / LOG):
        if key := _key(run.branch):
            story(key).test_runs += 1
            story(key).red_runs += 1 if run.failed else 0
    gate_log = repo / GATE_LOG
    if gate_log.exists():
        for line in gate_log.read_text().splitlines():
            if line.strip() and (key := _key(json.loads(line).get("branch", ""))):
                story(key).gate_blocks += 1
    overrides = repo / ".aigile" / "overrides.toml"
    if overrides.exists():
        for entry in tomllib.loads(overrides.read_text()).get("override", []):
            if key := entry.get("story", ""):
                story(key).overrides += 1
    return sorted(stories.values(), key=lambda m: m.story)


def metrics_report(repo: Path) -> str:
    rows = [
        "| Story | Lead time (days) | Test runs | Red runs | Gate blocks | Overrides |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for m in collect(repo):
        lead = "" if m.lead_time_days is None else f"{m.lead_time_days}"
        rows.append(f"| {m.story} | {lead} | {m.test_runs} | {m.red_runs} | {m.gate_blocks} | {m.overrides} |")
    return "## AIgile metrics\n\n" + "\n".join(rows) + "\n"
