"""SessionStart: remind the agent of the harness and list the example maps that still block Gherkin."""

from __future__ import annotations

from _harness import payload, project_dir, settings
from example_map import advice, gherkin_blockers, parse


def main() -> None:
    project = project_dir(payload())
    conf = settings(project)
    lines = [
        "AIgile Harness is active. Follow AIGILE.md: example map, then Gherkin, then one failing test at a time.",
        "Gate configuration is human-owned. Record a PO approval only when the PO gives it explicitly",
        "in this conversation, with their name; never infer it.",
    ]
    maps = sorted((project / conf["examples_dir"]).glob("*.md")) if (project / conf["examples_dir"]).is_dir() else []
    notes = []
    for path in maps:
        if path.name.startswith("_") or path.name == "README.md":
            continue
        m = parse(path.read_text(encoding="utf-8"))
        notes += gherkin_blockers(m) + advice(m)
    if notes:
        lines.append("Example maps waiting on the PO:")
        lines += [f"- {n}" for n in notes]
    print("\n".join(lines))


if __name__ == "__main__":
    main()
