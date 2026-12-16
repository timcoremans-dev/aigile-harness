"""Example-to-scenario gate: once the PO approved a story's Gherkin, every green example
in its map has a scenario tagged with the example's ID."""

from __future__ import annotations

import tomllib
from pathlib import Path

from aigile_harness.example_map import missing_scenarios, parse
from aigile_harness.suppressions import Finding


def project_settings(repo: Path) -> dict[str, str]:
    path = repo / ".aigile" / "config.toml"
    found = tomllib.loads(path.read_text()).get("project", {}) if path.exists() else {}
    return {"features_dir": "features", "examples_dir": "examples", "src_dir": "src", "tests_dir": "tests", **found}


def check_examples(repo: Path) -> list[Finding]:
    conf = project_settings(repo)
    features = "\n".join(
        p.read_text(encoding="utf-8") for p in sorted((repo / conf["features_dir"]).rglob("*.feature"))
    )
    findings = []
    for path in sorted((repo / conf["examples_dir"]).glob("*.md")):
        if path.name.startswith("_") or path.name == "README.md":
            continue
        m = parse(path.read_text(encoding="utf-8"))
        if not m.gherkin_approved_by:
            continue
        for example_id in missing_scenarios(m, features):
            findings.append(
                Finding(
                    "examples", example_id, f"{m.story}: example {example_id} has no scenario tagged @ex-{example_id}"
                )
            )
    return findings
