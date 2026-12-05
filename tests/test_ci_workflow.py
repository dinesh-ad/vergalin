"""CI's Accessibility job runs its work only when a pull request touches what that work checks.

The job's first step, "What this pull request changes", reads `git diff --name-only HEAD^1 HEAD`:
a pull request's checkout is GitHub's merge commit, whose first parent is the base branch. These
tests run that step's own shell text, read from ci.yml as the gate test reads its step, in a
throwaway repository whose last commit changes the given files, and read what it writes to
GITHUB_OUTPUT. They also hold every later step of the job to one of its three conditions.

There is no YAML library here, so ci.yml is read as text.
"""

import re
import subprocess
import textwrap
from collections.abc import Callable
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CI = ROOT / ".github" / "workflows" / "ci.yml"
STEP = "What this pull request changes"

type Run = Callable[..., subprocess.CompletedProcess[str]]
CONDITIONS = {
    "if: steps.scope.outputs.any == 'true'",
    "if: steps.scope.outputs.site == 'true'",
    "if: steps.scope.outputs.checker == 'true'",
}


def _job() -> str:
    text = CI.read_text(encoding="utf-8")
    start = text.index("\n  accessibility:\n")
    end = re.compile(r"^  [a-z][a-z0-9_-]*:\n", re.MULTILINE).search(text, start + 2)
    assert end is not None
    return text[start : end.start()]


def _steps() -> list[str]:
    return re.split(r"\n      - ", _job().split("\n    steps:\n", 1)[1])[1:]


def _script() -> str:
    (step,) = [s for s in _steps() if s.startswith(f"name: {STEP}\n")]
    block = step.split("        run: |\n", 1)[1]
    return textwrap.dedent(block)


def scope(
    run: Run, throwaway: Path, monkeypatch: pytest.MonkeyPatch, event: str, *changed: str
) -> dict[str, str]:
    """Run the step in a repository whose last commit changes `changed`, as for `event`."""
    repo = throwaway / "repo"
    assert run("git", "init", "-q", "repo").returncode == 0
    (repo / "README.md").write_text("base\n", encoding="utf-8")
    assert run("git", "add", "-A", cwd=repo).returncode == 0
    assert run("git", "commit", "-qm", "base", cwd=repo).returncode == 0
    for name in changed:
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text("changed\n", encoding="utf-8")
    assert run("git", "add", "-A", cwd=repo).returncode == 0
    assert run("git", "commit", "-qm", "change", "--allow-empty", cwd=repo).returncode == 0
    output = throwaway / "output"
    output.write_text("", encoding="utf-8")
    monkeypatch.setenv("EVENT", event)
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    script = throwaway / "scope.sh"
    script.write_text(_script(), encoding="utf-8")
    done = run("bash", "-eo", "pipefail", script, cwd=repo)
    assert done.returncode == 0, done.stdout + done.stderr
    return dict(line.split("=", 1) for line in output.read_text(encoding="utf-8").splitlines())


@pytest.mark.parametrize(
    ("changed", "site", "checker"),
    [
        (["README.md", "docs/invariants.md"], "false", "false"),
        (["scripts/check-headers.py", "tests/test_check_headers.py"], "false", "false"),
        (["site/src/pages/index.astro"], "true", "false"),
        (["tests/fixtures/tree/family-mode.json"], "true", "false"),
        (["site/scripts/accessibility.mjs"], "true", "true"),
        (["site/scripts/serve-dist.mjs"], "true", "true"),
        (["tests/test_accessibility.py"], "true", "true"),
        (["tests/fixtures/accessibility/page.html"], "true", "true"),
        (["site/pnpm-lock.yaml"], "true", "true"),
        ([".github/workflows/ci.yml"], "true", "true"),
        (["pyproject.toml"], "false", "true"),
        (["uv.lock"], "false", "true"),
        ([".nvmrc"], "true", "true"),
        (["tests/conftest.py"], "false", "true"),
        ([".python-version"], "false", "true"),
    ],
)
def test_a_pull_request_runs_only_what_its_change_needs(
    run: Run,
    throwaway: Path,
    monkeypatch: pytest.MonkeyPatch,
    changed: list[str],
    site: str,
    checker: str,
) -> None:
    got = scope(run, throwaway, monkeypatch, "pull_request", *changed)
    any_ = "true" if "true" in (site, checker) else "false"
    assert got == {"site": site, "checker": checker, "any": any_}


def test_a_push_to_main_runs_everything(
    run: Run, throwaway: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    got = scope(run, throwaway, monkeypatch, "push", "README.md")
    assert got == {"site": "true", "checker": "true", "any": "true"}


def test_the_checkout_fetches_the_merge_commits_parent() -> None:
    checkout = _steps()[0]
    assert checkout.startswith("uses: actions/checkout@")
    assert "          fetch-depth: 2\n" in checkout


def test_the_scope_step_comes_first_and_every_later_step_has_its_condition() -> None:
    steps = _steps()
    assert steps[1].startswith(f"name: {STEP}\n")
    assert "        id: scope\n" in steps[1]
    for step in steps[2:]:
        found = {c for c in CONDITIONS if f"        {c}\n" in step}
        assert len(found) == 1, f"a step without one scope condition: {step.splitlines()[0]}"
