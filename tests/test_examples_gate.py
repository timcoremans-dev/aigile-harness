"""The example-to-scenario gate, overrides, and the copy of example_map.py the plugin carries."""

from pathlib import Path

from aigile_harness.examples_gate import check_examples
from aigile_harness.overrides import Override, apply_overrides, read_overrides
from aigile_harness.suppressions import Finding

HARNESS = Path(__file__).resolve().parents[1]

MAP = """---
story: SGM-12
status: approved
approved_by: Tim
gherkin_approved_by: {gherkin}
---

# SGM-12: Log a game

## Rules

### R1: r

- **E1:** e1
- **E2:** e2
"""


def project(tmp_path, gherkin="Tim", features="@SGM-12 @ex-SGM-12-R1-E1\nScenario: a\n"):
    (tmp_path / "examples").mkdir()
    (tmp_path / "examples/SGM-12.md").write_text(MAP.format(gherkin=gherkin))
    (tmp_path / "examples/_template.md").write_text("---\nstory: X-0\n---\n")
    (tmp_path / "features/games").mkdir(parents=True)
    (tmp_path / "features/games/log.feature").write_text(features)
    return tmp_path


def test_an_example_without_a_scenario_is_a_finding_once_the_gherkin_is_approved(tmp_path):
    findings = check_examples(project(tmp_path))
    assert [f.message for f in findings] == ["SGM-12: example SGM-12-R1-E2 has no scenario tagged @ex-SGM-12-R1-E2"]


def test_maps_whose_gherkin_is_not_approved_yet_are_not_checked(tmp_path):
    assert check_examples(project(tmp_path, gherkin="")) == []


def test_every_example_covered_passes(tmp_path):
    features = "@ex-SGM-12-R1-E1\nScenario: a\n@ex-SGM-12-R1-E2\nScenario: b\n"
    assert check_examples(project(tmp_path, features=features)) == []


def test_an_override_with_a_reason_and_a_human_lifts_a_finding(tmp_path):
    (tmp_path / ".aigile").mkdir()
    (tmp_path / ".aigile/overrides.toml").write_text(
        '[[override]]\ngate = "suppressions"\nmatch = "tests/test_old.py::test_x"\n'
        'reason = "replaced by a scenario"\napproved_by = "Tim"\n'
    )
    overrides = read_overrides(tmp_path)
    findings = [
        Finding("suppressions", "tests/test_old.py::test_x", "deleted"),
        Finding("suppressions", "src/a.py:3", "noqa"),
    ]
    remaining, used = apply_overrides(findings, overrides)
    assert [f.subject for f in remaining] == ["src/a.py:3"]
    assert used == [Override("suppressions", "tests/test_old.py::test_x", "replaced by a scenario", "Tim")]


def test_an_override_without_a_reason_or_a_human_does_not_count(tmp_path):
    (tmp_path / ".aigile").mkdir()
    (tmp_path / ".aigile/overrides.toml").write_text('[[override]]\ngate = "suppressions"\nmatch = "x"\n')
    findings = [Finding("suppressions", "x", "deleted")]
    remaining, used = apply_overrides(findings, read_overrides(tmp_path))
    assert (len(remaining), used) == (1, [])


def test_the_plugin_carries_an_identical_copy_of_example_map():
    package = (HARNESS / "src/aigile_harness/example_map.py").read_text()
    assert (HARNESS / "plugin/scripts/example_map.py").read_text() == package
