"""PreToolUse gates on feature files.

- No Gherkin for a story whose example map has open questions or no PO approval.
- No building a scenario (removing its @wip) before the PO approved the story's Gherkin.
"""

from __future__ import annotations

import re

from _harness import deny, gate, payload, project_dir, relative, settings
from example_map import build_blockers, gherkin_blockers, parse


def _wip_count(text: str, story: str) -> int:
    """Tag lines that carry both the story's key and @wip."""
    return sum(1 for line in text.splitlines() if f"@{story}" in line.split() and "@wip" in line.split())


def main() -> None:
    data = payload()
    project = project_dir(data)
    conf = settings(project)
    tool = data.get("tool_input", {})
    path = relative(project, tool.get("file_path", ""))
    if not (path.startswith(conf["features_dir"].rstrip("/") + "/") and path.endswith(".feature")):
        return
    text = tool.get("content") or tool.get("new_string") or ""
    target = project / path
    before = target.read_text(encoding="utf-8") if target.exists() else ""
    if "content" in tool:
        after = tool["content"]
    else:
        after = before.replace(tool.get("old_string", ""), tool.get("new_string", ""), 1)
    prefix = re.escape(conf["story_key_prefix"]) if conf["story_key_prefix"] else r"[A-Z][A-Z0-9]*"
    stories = sorted(set(re.findall(rf"@({prefix}-\d+)\b", text + before)))
    adds = set(re.findall(rf"@({prefix}-\d+)\b", text))
    problems = []
    for story in stories:
        builds = _wip_count(before, story) > _wip_count(after, story)
        if story not in adds and not builds:
            continue
        map_path = project / conf["examples_dir"] / f"{story}.md"
        if not map_path.exists():
            problems.append(
                f"{story} has no example map at {conf['examples_dir']}/{story}.md. Run example mapping first."
            )
            continue
        m = parse(map_path.read_text(encoding="utf-8"))
        problems += gherkin_blockers(m)
        if builds:
            problems += build_blockers(m)
    if problems:
        deny(" ".join(problems), project, "gherkin")


if __name__ == "__main__":
    gate(main)
