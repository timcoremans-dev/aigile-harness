"""PreToolUse: no Gherkin for a story whose example map has open questions or no PO approval."""

from __future__ import annotations

import re

from _harness import deny, gate, payload, project_dir, relative, settings
from example_map import gherkin_blockers, parse


def main() -> None:
    data = payload()
    project = project_dir(data)
    conf = settings(project)
    tool = data.get("tool_input", {})
    path = relative(project, tool.get("file_path", ""))
    if not (path.startswith(conf["features_dir"].rstrip("/") + "/") and path.endswith(".feature")):
        return
    text = tool.get("content") or tool.get("new_string") or ""
    prefix = re.escape(conf["story_key_prefix"]) if conf["story_key_prefix"] else r"[A-Z][A-Z0-9]*"
    stories = sorted(set(re.findall(rf"@({prefix}-\d+)\b", text)))
    problems = []
    for story in stories:
        map_path = project / conf["examples_dir"] / f"{story}.md"
        if not map_path.exists():
            problems.append(
                f"{story} has no example map at {conf['examples_dir']}/{story}.md. Run example mapping first."
            )
        else:
            problems += gherkin_blockers(parse(map_path.read_text(encoding="utf-8")))
    if problems:
        deny(" ".join(problems))


if __name__ == "__main__":
    gate(main)
