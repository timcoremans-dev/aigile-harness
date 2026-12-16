"""PostToolUse: run the project's gates (pre-commit) on the edited file and hand findings back.

Autofixes (ruff --fix, formatting) are applied; whatever is still wrong after a second run
goes back to the agent (exit code 2), so it fixes it before moving on.
"""

from __future__ import annotations

import shutil
import subprocess
import sys

from _harness import payload, project_dir


def run(project, path):  # type: ignore[no-untyped-def]  # reason: tiny helper in a stdlib-only hook
    return subprocess.run(["pre-commit", "run", "--files", path], cwd=project, capture_output=True, text=True)


def main() -> int:
    data = payload()
    project = project_dir(data)
    path = data.get("tool_input", {}).get("file_path")
    if not path or not (project / ".pre-commit-config.yaml").exists() or not shutil.which("pre-commit"):
        return 0
    result = run(project, path)
    if result.returncode != 0:
        result = run(project, path)  # the first run may only have applied autofixes
    if result.returncode != 0:
        print(
            f"AIgile Harness: the gates found problems in {path}. Fix them before moving on.\n"
            f"{result.stdout}{result.stderr}",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
