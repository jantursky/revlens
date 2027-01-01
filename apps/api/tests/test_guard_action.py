"""Runs the command of the published action the way a runner would, without GitHub."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).parents[3]
BASH = shutil.which("bash") or "/bin/bash"


def run_action(tmp_path: Path, checks: Path) -> subprocess.CompletedProcess[str]:
    action = yaml.safe_load((ROOT / "guard-action/action.yml").read_text(encoding="utf-8"))
    step = action["runs"]["steps"][-1]
    environment = os.environ | {
        "GITHUB_ACTION_PATH": str(ROOT / "guard-action"),
        "UV_PROJECT_ENVIRONMENT": str(tmp_path / "venv"),
        "CHECKS": str(checks),
        "INDEX": str(ROOT / "demo/index.json"),
        "RECORDINGS": str(ROOT / "demo/matches.json"),
    }
    environment.pop("VIRTUAL_ENV", None)
    return subprocess.run(  # noqa: S603 - the script is the one in this repository
        [BASH, "-euo", "pipefail", "-c", step["run"]],
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )


def test_unchanged_documents_pass(tmp_path: Path) -> None:
    result = run_action(tmp_path, ROOT / "demo/checks.yaml")

    assert result.returncode == 0, result.stdout + result.stderr
    assert "12 of 12 checks passed" in result.stdout


def test_a_changed_answer_fails_the_step(tmp_path: Path) -> None:
    content = yaml.safe_load((ROOT / "demo/checks.yaml").read_text(encoding="utf-8"))
    answered = next(q for q in content["questions"] if q["expect"]["status"] == "answered")
    answered["expect"]["value"] += 10
    changed = tmp_path / "checks.yaml"
    changed.write_text(yaml.safe_dump(content), encoding="utf-8")

    result = run_action(tmp_path, changed)

    assert result.returncode == 1
    assert f"FAIL {answered['id']}" in result.stdout


@pytest.mark.parametrize("name", ["checks", "index", "recordings"])
def test_inputs_reach_the_script_through_the_environment(name: str) -> None:
    text = (ROOT / "guard-action/action.yml").read_text(encoding="utf-8")

    assert "${{ inputs." + name + " }}" not in text.split("run:", maxsplit=1)[1]
