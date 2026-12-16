"""Example maps (Cucumber style): parse the map file, apply its gates, draw the board.

The map file is the master copy (examples/<KEY>-<n>.md); the board is a generated view.
Standard library only, so the plugin's hooks run without installing anything.

    python3 example_map.py board examples/<KEY>-<n>.md -o board.html
    python3 example_map.py check examples/<KEY>-<n>.md
"""

from __future__ import annotations

import argparse
import html
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

MAX_RULES = 6


@dataclass
class Example:
    id: str
    text: str


@dataclass
class Rule:
    id: str
    text: str
    examples: list[Example] = field(default_factory=list)


@dataclass
class Question:
    id: str
    text: str
    open: bool


@dataclass
class ExampleMap:
    story: str
    title: str
    status: str
    approved_by: str
    gherkin_approved_by: str = ""
    rules: list[Rule] = field(default_factory=list)
    questions: list[Question] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)


_FRONT = re.compile(r"\A---\n(.*?)\n---\n", re.S)
_RULE = re.compile(r"^### (R\d+): (.+)$")
_EXAMPLE = re.compile(r"^- \*\*(E\d+):\*\* (.+)$")
_QUESTION = re.compile(r"^- \[( |x|X)\] \*\*(Q\d+):\*\* (.+)$")


def parse(text: str) -> ExampleMap:
    front: dict[str, str] = {}
    if m := _FRONT.match(text):
        for line in m.group(1).splitlines():
            key, _, value = line.partition(":")
            front[key.strip()] = value.split("#")[0].strip()
        text = text[m.end() :]
    story = front.get("story", "")
    title = ""
    result = ExampleMap(
        story, title, front.get("status", "draft"), front.get("approved_by", ""), front.get("gherkin_approved_by", "")
    )
    section = ""
    for line in text.splitlines():
        if line.startswith("# ") and not result.title:
            result.title = line[2:].split(":", 1)[-1].strip()
        elif line.startswith("## "):
            section = line[3:].strip().lower()
        elif section == "rules" and (r := _RULE.match(line)):
            result.rules.append(Rule(r.group(1), r.group(2).strip()))
        elif section == "rules" and result.rules and (e := _EXAMPLE.match(line)):
            rule = result.rules[-1]
            rule.examples.append(Example(f"{story}-{rule.id}-{e.group(1)}", e.group(2).strip()))
        elif section == "questions" and (q := _QUESTION.match(line)):
            result.questions.append(Question(q.group(2), q.group(3).strip(), q.group(1) == " "))
        elif section == "assumptions" and line.startswith("- "):
            result.assumptions.append(line[2:].strip())
    return result


def gherkin_blockers(m: ExampleMap) -> list[str]:
    """Reasons why Gherkin may not be written for this story yet."""
    problems = []
    open_qs = [q.id for q in m.questions if q.open]
    if open_qs:
        noun, pronoun = ("question", "it") if len(open_qs) == 1 else ("questions", "them")
        problems.append(
            f"{m.story} has {len(open_qs)} open {noun}: {', '.join(open_qs)}. Answer {pronoun} before writing Gherkin."
        )
    if m.status != "approved" or not m.approved_by:
        problems.append(f"{m.story} is not approved by the PO yet (status: {m.status}).")
    return problems


def build_blockers(m: ExampleMap) -> list[str]:
    """Reasons why the story's scenarios may not be built yet (their @wip removed)."""
    if not m.gherkin_approved_by:
        return [f"Gherkin for {m.story} is not approved by the PO yet: show the PO the feature diff first."]
    return []


def advice(m: ExampleMap) -> list[str]:
    if len(m.rules) > MAX_RULES:
        return [f"{m.story} has {len(m.rules)} rules (more than {MAX_RULES}): propose a split to the PO."]
    return []


def missing_scenarios(m: ExampleMap, features_text: str) -> list[str]:
    """Green examples that no scenario is tagged with (@ex-<id>)."""
    tags = set(re.findall(r"@ex-(\S+)", features_text))
    return [e.id for r in m.rules for e in r.examples if e.id not in tags]


# The board

_CSS = """
body{font-family:system-ui,sans-serif;background:#f4f1ea;margin:24px;color:#222}
h1{font-size:20px;font-weight:600}
.meta{color:#666;font-size:13px;margin-bottom:16px}
.board{display:flex;flex-direction:column;gap:16px}
.row{display:flex;gap:12px;align-items:flex-start;flex-wrap:wrap}
.col{display:flex;flex-direction:column;gap:10px;width:200px}
.card{padding:10px 12px;font-size:14px;line-height:1.35;box-shadow:1px 2px 4px rgba(0,0,0,.18);min-height:60px}
.card small{display:block;font-size:11px;opacity:.6;margin-bottom:4px}
.story{background:#ffe066;width:420px;font-weight:600}
.rule{background:#8ec5ff}
.example{background:#a6e3a1}
.question{background:#ff9b9b}
.question.answered{opacity:.45;text-decoration:line-through}
.questions{display:flex;gap:12px;flex-wrap:wrap}
"""


def _card(kind: str, label: str, text: str) -> str:
    return f'<div class="card {kind}"><small>{html.escape(label)}</small>{html.escape(text)}</div>'


def board(m: ExampleMap) -> str:
    columns = "".join(
        '<div class="col">'
        + _card("rule", r.id, r.text)
        + "".join(_card("example", e.id.removeprefix(f"{m.story}-"), e.text) for e in r.examples)
        + "</div>"
        for r in m.rules
    )
    questions = "".join(_card("question " + ("open" if q.open else "answered"), q.id, q.text) for q in m.questions)
    notes = advice(m) + gherkin_blockers(m)
    return (
        f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>{html.escape(m.story)} example map</title>"
        f"<style>{_CSS}</style></head><body>"
        f"<h1>Example map</h1><div class='meta'>{html.escape(m.status)}"
        + (f" · approved by {html.escape(m.approved_by)}" if m.approved_by else "")
        + "".join(f"<br>{html.escape(n)}" for n in notes)
        + "</div><div class='board'>"
        f"<div class='row'>{_card('story', m.story, m.title)}</div>"
        f"<div class='row'>{columns}</div>"
        f"<div class='questions'>{questions}</div>"
        "</div></body></html>"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("board", help="write the post-it board as HTML")
    b.add_argument("map")
    b.add_argument("-o", "--output")
    c = sub.add_parser("check", help="report the gates on a map")
    c.add_argument("map")
    args = parser.parse_args(argv)
    m = parse(Path(args.map).read_text(encoding="utf-8"))
    if args.command == "board":
        out = Path(args.output or Path(args.map).with_suffix(".html"))
        out.write_text(board(m) + "\n", encoding="utf-8")
        print(out)
        return 0
    problems = gherkin_blockers(m)
    for line in problems + advice(m):
        print(line)
    if not problems:
        print(f"{m.story}: ready for Gherkin.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
