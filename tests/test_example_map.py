"""Example maps: reading the file, the gates on it, and the post-it board."""

import importlib.util
import sys
from pathlib import Path

HARNESS = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("example_map", HARNESS / "plugin/scripts/example_map.py")
assert spec and spec.loader
example_map = importlib.util.module_from_spec(spec)
sys.modules["example_map"] = example_map
spec.loader.exec_module(example_map)

MAP = """---
story: SGM-12
status: draft
approved_by:
---

# SGM-12: Log a football game

## Rules

### R1: A game counts as a high-load session

- **E1:** A 90-minute game adds a session with load 8
- **E2:** A 20-minute substitute appearance adds load 3

### R2: Only one game per day

- **E1:** A second game on the same day is refused

## Questions

- [ ] **Q1:** Does a friendly count as a game?
- [x] **Q2:** Is extra time counted? Yes, in minutes played.

## Assumptions

- The athlete plays outfield, not goalkeeper (confirmed by the PO).
"""


def parse(text=MAP):
    return example_map.parse(text)


def test_the_story_and_its_status_come_from_the_front_matter():
    m = parse()
    assert (m.story, m.title, m.status, m.approved_by) == ("SGM-12", "Log a football game", "draft", "")


def test_rules_carry_their_examples_with_card_ids():
    m = parse()
    assert [r.id for r in m.rules] == ["R1", "R2"]
    assert [(e.id, e.text) for e in m.rules[0].examples] == [
        ("SGM-12-R1-E1", "A 90-minute game adds a session with load 8"),
        ("SGM-12-R1-E2", "A 20-minute substitute appearance adds load 3"),
    ]


def test_questions_are_open_until_ticked():
    m = parse()
    assert [(q.id, q.open) for q in m.questions] == [("Q1", True), ("Q2", False)]


def test_an_open_question_blocks_gherkin():
    assert "SGM-12 has 1 open question: Q1. Answer it before writing Gherkin." in example_map.gherkin_blockers(parse())


def test_a_map_that_is_not_approved_blocks_gherkin():
    assert "SGM-12 is not approved by the PO yet (status: draft)." in example_map.gherkin_blockers(parse())


def test_an_approved_map_without_open_questions_lets_gherkin_through():
    text = (
        MAP.replace("status: draft", "status: approved")
        .replace("approved_by:", "approved_by: Tim")
        .replace("- [ ] **Q1:**", "- [x] **Q1:**")
    )
    assert example_map.gherkin_blockers(parse(text)) == []


def test_approval_without_a_named_human_does_not_count():
    text = MAP.replace("status: draft", "status: approved").replace("- [ ] **Q1:**", "- [x] **Q1:**")
    assert example_map.gherkin_blockers(parse(text)) == ["SGM-12 is not approved by the PO yet (status: approved)."]


def test_more_than_six_rules_suggests_a_split():
    rules = "".join(f"### R{i}: rule {i}\n\n- **E1:** example\n\n" for i in range(1, 8))
    m = parse(MAP.split("## Rules")[0] + "## Rules\n\n" + rules + "## Questions\n")
    assert example_map.advice(m) == ["SGM-12 has 7 rules (more than 6): propose a split to the PO."]


def test_the_board_shows_every_card_in_its_colour():
    html = example_map.board(parse())
    assert html.count('class="card story"') == 1
    assert html.count('class="card rule"') == 2
    assert html.count('class="card example"') == 3
    assert html.count('class="card question open"') == 1
    assert html.count('class="card question answered"') == 1
    assert "Does a friendly count as a game?" in html


def test_the_board_escapes_card_text():
    html = example_map.board(parse(MAP.replace("load 8", "load <8>")))
    assert "load &lt;8&gt;" in html


def test_missing_scenarios_are_the_green_examples_no_feature_tags():
    features = "@SGM-12 @ex-SGM-12-R1-E1\nScenario: full game\n@ex-SGM-12-R2-E1\nScenario: two games\n"
    assert example_map.missing_scenarios(parse(), features) == ["SGM-12-R1-E2"]
