"""The plugin's own hooks, run as Claude Code runs them: a JSON payload on stdin."""

import json
import subprocess
import sys
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1] / "plugin"

APPROVED = (
    "---\nstory: SGM-12\nstatus: approved\napproved_by: Tim\n---\n\n# SGM-12: Log a game\n\n"
    "## Rules\n\n### R1: r\n\n- **E1:** e\n\n## Questions\n\n- [x] **Q1:** q\n"
)
OPEN = APPROVED.replace("- [x] **Q1:**", "- [ ] **Q1:**")


def hook(name: str, payload: dict, project: Path) -> subprocess.CompletedProcess[str]:
    env = {"CLAUDE_PROJECT_DIR": str(project), "PATH": "/usr/bin:/bin", "CLAUDE_PLUGIN_ROOT": str(PLUGIN)}
    return subprocess.run(
        [sys.executable, str(PLUGIN / "hooks" / name)],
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
