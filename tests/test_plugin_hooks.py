"""The plugin's own hooks, run as Claude Code runs them: a JSON payload on stdin."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1] / "plugin"

APPROVED = (
    "---\nstory: SGM-12\nstatus: approved\napproved_by: Tim\n---\n\n# SGM-12: Log a game\n\n"
    "## Rules\n\n### R1: r\n\n- **E1:** e\n\n## Questions\n\n- [x] **Q1:** q\n"
)
OPEN = APPROVED.replace("- [x] **Q1:**", "- [ ] **Q1:**")


# The hooks run on whatever `python3` the machine has: macOS ships 3.9.
PYTHONS = [sys.executable] + [p for p in [shutil.which("python3.9")] if p]


@pytest.fixture(params=PYTHONS, ids=lambda p: Path(p).name)
def python(request: pytest.FixtureRequest) -> str:
    return request.param


def hook(name: str, payload: dict, project: Path, python: str = sys.executable) -> subprocess.CompletedProcess[str]:
    env = {"CLAUDE_PROJECT_DIR": str(project), "PATH": "/usr/bin:/bin", "CLAUDE_PLUGIN_ROOT": str(PLUGIN)}
    return subprocess.run(
        [python, str(PLUGIN / "hooks" / name)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env=env,
    )


def write(project: Path, path: str, content: str) -> dict:
    return {
        "hook_event_name": "PreToolUse",
        "tool_name": "Write",
        "cwd": str(project),
        "tool_input": {"file_path": str(project / path), "content": content},
    }


def decision(result: subprocess.CompletedProcess[str]) -> str:
    if not result.stdout.strip():
        return "allow"
    return json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"]


def project_with(tmp_path: Path, map_text: str | None) -> Path:
    (tmp_path / "examples").mkdir()
    if map_text:
        (tmp_path / "examples" / "SGM-12.md").write_text(map_text)
    return tmp_path


FEATURE = "Feature: Games\n\n  @SGM-12 @wip @ex-SGM-12-R1-E1\n  Scenario: a game\n    Given x\n"


def test_gherkin_for_an_approved_map_without_open_questions_is_allowed(tmp_path):
    project = project_with(tmp_path, APPROVED)
    assert decision(hook("gherkin_gate.py", write(project, "features/games/log.feature", FEATURE), project)) == "allow"


def test_gherkin_for_a_story_with_an_open_question_is_blocked(tmp_path):
    project = project_with(tmp_path, OPEN)
    result = hook("gherkin_gate.py", write(project, "features/games/log.feature", FEATURE), project)
    assert decision(result) == "deny"
    assert "open question: Q1" in result.stdout


def test_gherkin_for_a_story_without_an_example_map_is_blocked(tmp_path):
    project = project_with(tmp_path, None)
    result = hook("gherkin_gate.py", write(project, "features/games/log.feature", FEATURE), project)
    assert decision(result) == "deny"
    assert "examples/SGM-12.md" in result.stdout


def test_other_files_are_not_the_gherkin_gates_business(tmp_path):
    project = project_with(tmp_path, OPEN)
    assert decision(hook("gherkin_gate.py", write(project, "src/x.py", "@SGM-12"), project)) == "allow"


def test_the_story_key_prefix_comes_from_the_project_settings(tmp_path):
    project = project_with(tmp_path, None)
    (project / ".aigile").mkdir()
    (project / ".aigile" / "config.toml").write_text('[project]\nstory_key_prefix = "ABC"\nfeatures_dir = "specs"\n')
    assert decision(hook("gherkin_gate.py", write(project, "specs/a.feature", FEATURE), project)) == "allow"
    blocked = hook("gherkin_gate.py", write(project, "specs/a.feature", FEATURE.replace("SGM-12", "ABC-3")), project)
    assert decision(blocked) == "deny"


def test_an_edit_is_judged_on_the_text_it_adds(tmp_path):
    project = project_with(tmp_path, OPEN)
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Edit",
        "cwd": str(project),
        "tool_input": {
            "file_path": str(project / "features/a.feature"),
            "old_string": "x",
            "new_string": "@SGM-12\nScenario: y",
        },
    }
    assert decision(hook("gherkin_gate.py", payload, project)) == "deny"


def test_the_session_start_lists_maps_that_still_block_gherkin(tmp_path):
    project = project_with(tmp_path, OPEN)
    result = hook("session_start.py", {"hook_event_name": "SessionStart"}, project)
    assert result.returncode == 0
    assert "AIgile Harness" in result.stdout
    assert "SGM-12 has 1 open question: Q1" in result.stdout


def test_after_an_edit_lint_findings_go_back_to_the_agent(tmp_path):
    project = tmp_path
    (project / ".pre-commit-config.yaml").write_text("repos: []\n")
    fake = tmp_path / "bin"
    fake.mkdir()
    (fake / "pre-commit").write_text("#!/bin/sh\necho 'ruff: F401 unused import'\nexit 1\n")
    (fake / "pre-commit").chmod(0o755)
    payload = {
        "hook_event_name": "PostToolUse",
        "tool_name": "Write",
        "cwd": str(project),
        "tool_input": {"file_path": str(project / "src/x.py")},
    }
    env = {"CLAUDE_PROJECT_DIR": str(project), "PATH": f"{fake}:/usr/bin:/bin"}
    result = subprocess.run(
        [sys.executable, str(PLUGIN / "hooks/after_edit.py")],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env=env,
    )
    assert result.returncode == 2
    assert "F401 unused import" in result.stderr


def test_after_an_edit_a_clean_file_passes_quietly(tmp_path):
    project = tmp_path
    (project / ".pre-commit-config.yaml").write_text("repos: []\n")
    fake = tmp_path / "bin"
    fake.mkdir()
    (fake / "pre-commit").write_text("#!/bin/sh\nexit 0\n")
    (fake / "pre-commit").chmod(0o755)
    payload = {
        "hook_event_name": "PostToolUse",
        "tool_name": "Edit",
        "cwd": str(project),
        "tool_input": {"file_path": str(project / "src/x.py")},
    }
    env = {"CLAUDE_PROJECT_DIR": str(project), "PATH": f"{fake}:/usr/bin:/bin"}
    result = subprocess.run(
        [sys.executable, str(PLUGIN / "hooks/after_edit.py")],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env=env,
    )
    assert (result.returncode, result.stderr) == (0, "")


def test_without_the_harness_in_the_project_the_hooks_stay_out_of_the_way(tmp_path):
    payload = {
        "hook_event_name": "PostToolUse",
        "tool_name": "Write",
        "cwd": str(tmp_path),
        "tool_input": {"file_path": str(tmp_path / "x.py")},
    }
    result = subprocess.run(
        [sys.executable, str(PLUGIN / "hooks/after_edit.py")],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env={"CLAUDE_PROJECT_DIR": str(tmp_path), "PATH": "/usr/bin:/bin"},
    )
    assert result.returncode == 0


def test_the_gherkin_gate_works_on_every_supported_python(tmp_path, python):
    project = project_with(tmp_path, OPEN)
    (project / ".aigile").mkdir()
    (project / ".aigile" / "config.toml").write_text('[project]\nstory_key_prefix = "SGM"\nfeatures_dir = "features"\n')
    result = hook("gherkin_gate.py", write(project, "features/a.feature", FEATURE), project, python)
    assert decision(result) == "deny", result.stderr
    assert "open question: Q1" in result.stdout


def test_the_session_start_works_on_every_supported_python(tmp_path, python):
    project = project_with(tmp_path, OPEN)
    result = hook("session_start.py", {"hook_event_name": "SessionStart"}, project, python)
    assert result.returncode == 0, result.stderr
    assert "SGM-12 has 1 open question: Q1" in result.stdout


def test_a_gate_that_crashes_blocks_instead_of_letting_the_write_through(tmp_path):
    project = project_with(tmp_path, APPROVED)
    (project / ".aigile").mkdir()
    (project / ".aigile" / "config.toml").write_text("[project\nbroken")
    result = hook("gherkin_gate.py", write(project, "features/a.feature", FEATURE), project)
    assert decision(result) == "deny"
    assert "could not run" in result.stdout


def test_several_open_questions_are_named_in_the_plural(tmp_path):
    project = project_with(tmp_path, OPEN.replace("## Questions\n\n", "## Questions\n\n- [ ] **Q2:** r\n"))
    result = hook("gherkin_gate.py", write(project, "features/a.feature", FEATURE), project)
    assert "2 open questions: Q2, Q1. Answer them before writing Gherkin." in result.stdout


# Starting TDD on a scenario (removing its @wip) needs the PO's approval of the Gherkin.

WIP_FEATURE = "Feature: Games\n\n  @SGM-12 @wip @ex-SGM-12-R1-E1\n  Scenario: a game\n    Given x\n"
BUILT_FEATURE = WIP_FEATURE.replace(" @wip", "")


def edit(project: Path, path: str, old: str, new: str) -> dict:
    return {
        "tool_name": "Edit",
        "tool_input": {"file_path": str(project / path), "old_string": old, "new_string": new},
    }


def test_removing_wip_before_the_po_approved_the_gherkin_is_blocked(tmp_path):
    project = project_with(tmp_path, APPROVED)
    (project / "features").mkdir()
    (project / "features/a.feature").write_text(WIP_FEATURE)
    result = hook("gherkin_gate.py", edit(project, "features/a.feature", "@SGM-12 @wip", "@SGM-12"), project)
    assert decision(result) == "deny"
    assert "Gherkin for SGM-12 is not approved by the PO yet" in result.stdout


def test_removing_wip_after_the_po_approved_the_gherkin_is_allowed(tmp_path):
    project = project_with(
        tmp_path, APPROVED.replace("approved_by: Tim\n", "approved_by: Tim\ngherkin_approved_by: Tim\n")
    )
    (project / "features").mkdir()
    (project / "features/a.feature").write_text(WIP_FEATURE)
    result = hook("gherkin_gate.py", edit(project, "features/a.feature", "@SGM-12 @wip", "@SGM-12"), project)
    assert decision(result) == "allow"


def test_rewriting_a_feature_file_without_its_wip_tags_counts_as_removing_them(tmp_path):
    project = project_with(tmp_path, APPROVED)
    (project / "features").mkdir()
    (project / "features/a.feature").write_text(WIP_FEATURE)
    assert decision(hook("gherkin_gate.py", write(project, "features/a.feature", BUILT_FEATURE), project)) == "deny"


def test_writing_new_wip_scenarios_needs_no_gherkin_approval_yet(tmp_path):
    project = project_with(tmp_path, APPROVED)
    assert decision(hook("gherkin_gate.py", write(project, "features/a.feature", WIP_FEATURE), project)) == "allow"


def test_a_block_is_written_to_the_gate_log_for_the_metrics(tmp_path):
    project = project_with(tmp_path, OPEN)
    subprocess.run(["git", "init", "-q", "-b", "feat/SGM-12-log-a-game", str(project)], check=True)
    hook("gherkin_gate.py", write(project, "features/games/log.feature", FEATURE), project)
    lines = (project / ".aigile" / "gate-log.jsonl").read_text().splitlines()
    entry = json.loads(lines[0])
    assert len(lines) == 1
    assert entry["gate"] == "gherkin"
    assert entry["branch"] == "feat/SGM-12-log-a-game"
    assert "open question: Q1" in entry["reason"]
    assert entry["at"]


def test_an_allowed_write_leaves_the_gate_log_alone(tmp_path):
    project = project_with(tmp_path, APPROVED)
    hook("gherkin_gate.py", write(project, "features/games/log.feature", FEATURE), project)
    assert not (project / ".aigile" / "gate-log.jsonl").exists()


def test_a_probity_block_is_written_to_the_gate_log(tmp_path):
    (tmp_path / "probity.config.ts").write_text("")
    fake = tmp_path / "bin"
    fake.mkdir()
    (fake / "npx").write_text(
        "#!/bin/sh\ncat >/dev/null\n"
        'echo \'{"hookSpecificOutput":{"permissionDecision":"deny","permissionDecisionReason":"no test first"}}\'\n'
    )
    (fake / "npx").chmod(0o755)
    env = {"CLAUDE_PROJECT_DIR": str(tmp_path), "PATH": f"{fake}:/usr/bin:/bin", "CLAUDE_PLUGIN_ROOT": str(PLUGIN)}
    result = subprocess.run(
        ["sh", str(PLUGIN / "hooks" / "probity.sh")], input="{}", capture_output=True, text=True, env=env
    )
    assert decision(result) == "deny"
    entry = json.loads((tmp_path / ".aigile" / "gate-log.jsonl").read_text())
    assert entry["gate"] == "probity"
    assert entry["reason"] == "no test first"
