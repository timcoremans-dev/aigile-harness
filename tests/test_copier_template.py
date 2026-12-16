"""The repo layer: what the Copier template puts into a new or an existing project."""

import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
import yaml
from copier import run_copy

HARNESS = Path(__file__).resolve().parents[1]
ANSWERS = {"project_name": "sgm-personal-trainer", "package_name": "sgm"}


def render(dst: Path, **answers: object) -> Path:
    run_copy(str(HARNESS), dst, data={**ANSWERS, **answers}, defaults=True, unsafe=True, vcs_ref="HEAD", quiet=True)
    return dst


@pytest.fixture(scope="module")
def project(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return render(tmp_path_factory.mktemp("new"))


GATE_FILES = [
    ".aigile/config.toml",
    ".copier-answers.yml",
    ".pre-commit-config.yaml",
    "ruff.toml",
    "mypy.ini",
    ".markdownlint-cli2.yaml",
    ".github/CODEOWNERS",
    ".github/workflows/aigile-gates.yml",
    "probity.config.ts",
    "AIGILE.md",
    "examples/README.md",
    "examples/_template.md",
]


@pytest.mark.parametrize("path", GATE_FILES)
def test_a_new_project_gets_every_gate_file(project: Path, path: str) -> None:
    assert (project / path).is_file()


def test_the_story_key_defaults_to_the_first_word_of_the_project(project: Path) -> None:
    config = tomllib.loads((project / ".aigile/config.toml").read_text())
    assert config["project"]["story_key_prefix"] == "SGM"


def test_by_default_the_agent_may_merge_once_the_gates_are_green(project: Path) -> None:
    config = tomllib.loads((project / ".aigile/config.toml").read_text())
    assert config["merge"]["human_merge_required"] is False
    assert "the agent may merge" in (project / "AIGILE.md").read_text()


def test_a_project_can_require_a_human_merge(tmp_path: Path) -> None:
    dst = render(tmp_path, human_merge_required=True)
    assert tomllib.loads((dst / ".aigile/config.toml").read_text())["merge"]["human_merge_required"] is True
    assert "a human merges every code PR" in (dst / "AIGILE.md").read_text()


def test_the_pre_commit_config_is_valid(project: Path) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "pre_commit", "validate-config", ".pre-commit-config.yaml"],
        cwd=project,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_ci_calls_the_harness_gates_workflow(project: Path) -> None:
    workflow = yaml.safe_load((project / ".github/workflows/aigile-gates.yml").read_text())
    assert workflow["jobs"]["gates"]["uses"].startswith("timcoremans-dev/aigile-harness/.github/workflows/gates.yml@")


def test_codeowners_protects_every_gate_file(project: Path) -> None:
    owned = (project / ".github/CODEOWNERS").read_text()
    for path in [
        "/.github/",
        "/.aigile/config.toml",
        "/.aigile/overrides.toml",
        "/.pre-commit-config.yaml",
        "/ruff.toml",
        "/mypy.ini",
        "/probity.config.ts",
    ]:
        assert path in owned


def test_the_agent_rules_follow_the_source_folder(tmp_path: Path) -> None:
    dst = render(tmp_path, src_dir="lib")
    rules = (dst / "probity.config.ts").read_text()
    assert "files: ['lib/**']" in rules
    assert "{{" not in rules


def test_architecture_rules_are_an_optional_module(project: Path, tmp_path: Path) -> None:
    assert not (project / ".importlinter").exists()
    assert "import-linter" not in (project / ".pre-commit-config.yaml").read_text()
    dst = render(tmp_path, import_linter=True)
    assert "root_package = sgm" in (dst / ".importlinter").read_text()
    assert "lint-imports" in (dst / ".pre-commit-config.yaml").read_text()
    assert "/.importlinter" in (dst / ".github/CODEOWNERS").read_text()


def test_applying_to_an_existing_project_keeps_its_own_files(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("[project]\nname = 'sgm'\n")
    (tmp_path / "CLAUDE.md").write_text("# SGM\n")
    render(tmp_path)
    assert (tmp_path / "pyproject.toml").read_text() == "[project]\nname = 'sgm'\n"
    assert (tmp_path / "CLAUDE.md").read_text() == "# SGM\n"
    assert (tmp_path / "AIGILE.md").is_file()


def test_ci_uses_the_harness_release_the_project_was_copied_from(tmp_path: Path) -> None:
    import shutil

    harness = tmp_path / "harness"
    shutil.copytree(HARNESS, harness, ignore=shutil.ignore_patterns(".venv", "*.egg-info", "__pycache__"))
    subprocess.run(
        [
            "git",
            "-C",
            str(harness),
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@example.com",
            "commit",
            "-qam",
            "x",
            "--allow-empty",
        ],
        check=True,
    )
    subprocess.run(["git", "-C", str(harness), "tag", "v9.8.7"], check=True)
    dst = tmp_path / "project"
    run_copy(str(harness), dst, data=ANSWERS, defaults=True, unsafe=True, quiet=True)
    workflow = yaml.safe_load((dst / ".github/workflows/aigile-gates.yml").read_text())
    assert workflow["jobs"]["gates"]["uses"].endswith("/gates.yml@v9.8.7")


def test_a_project_gets_a_gitignore_unless_it_has_one(project: Path, tmp_path: Path) -> None:
    assert ".venv/" in (project / ".gitignore").read_text()
    (tmp_path / ".gitignore").write_text("mine\n")
    render(tmp_path)
    assert (tmp_path / ".gitignore").read_text() == "mine\n"


def test_the_hooks_read_the_rendered_settings_on_python_3_9(project: Path) -> None:
    import json
    import shutil

    python39 = shutil.which("python3.9")
    if not python39:
        pytest.skip("reason: python3.9 is not installed here; CI installs it")
    (project / "examples").mkdir(exist_ok=True)
    payload = {
        "tool_name": "Write",
        "tool_input": {"file_path": str(project / "features/a.feature"), "content": "@SGM-1"},
    }
    result = subprocess.run(
        [python39, str(HARNESS / "plugin/hooks/gherkin_gate.py")],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env={"CLAUDE_PROJECT_DIR": str(project), "PATH": "/usr/bin:/bin"},
    )
    assert "SGM-1 has no example map" in result.stdout, result.stderr


def test_ci_may_post_the_quality_report_on_the_pr(project: Path) -> None:
    workflow = yaml.safe_load((project / ".github/workflows/aigile-gates.yml").read_text())
    assert workflow["permissions"]["pull-requests"] == "write"


def test_mutation_testing_is_opt_in(project: Path, tmp_path: Path) -> None:
    def mutation(dst: Path) -> bool:
        return yaml.safe_load((dst / ".github/workflows/aigile-gates.yml").read_text())["jobs"]["gates"]["with"][
            "mutation"
        ]

    assert mutation(project) is False
    assert mutation(render(tmp_path, mutation_testing=True)) is True


def test_the_agent_may_not_write_overrides_or_the_evidence_logs(project: Path) -> None:
    rules = (project / "probity.config.ts").read_text()
    for name in ["overrides", "gate-log", "tdd-log"]:
        assert name in rules


def test_the_gates_workflow_has_a_report_after_every_gate() -> None:
    gates = yaml.safe_load((HARNESS / ".github/workflows/gates.yml").read_text())
    report = gates["jobs"]["report"]
    assert set(report["needs"]) == set(gates["jobs"]) - {"report"}
    assert report["permissions"]["pull-requests"] == "write"
    assert "always()" in report["if"]
