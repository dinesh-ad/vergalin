"""The throwaway-repository guard that every test runs under (engineering-practices standard 6.11).

Each test runs in its own folder under the system temp folder, inside no repository, with
GIT_CEILING_DIRECTORIES at its parent, the global and system git config kept out, and git's own
variables (a hook exports GIT_INDEX_FILE and others) removed. Both names lists point at fake files
in that folder, so no test reads the maintainer's lists.
"""

import os
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

TIMEOUT = 60  # seconds for one command (standard 4.4)

type Run = Callable[..., subprocess.CompletedProcess[str]]


@pytest.fixture(autouse=True)
def throwaway(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    git = shutil.which("git")
    assert git is not None, "the tests need git"
    root = tmp_path.resolve()
    inside = next((d for d in (root, *root.parents) if (d / ".git").exists()), None)
    assert inside is None, f"{root} is inside the repository {inside}: a ceiling protects nothing"
    local = subprocess.run(
        [git, "rev-parse", "--local-env-vars"],
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
        check=True,
    )
    for name in local.stdout.split():
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(root)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(root.parent))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "Test")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "test@example.invalid")
    monkeypatch.setenv("VERGALIN_FAMILY_NAMES", str(root / "family-names.txt"))
    monkeypatch.setenv("VERGALIN_APPROVED_NAMES", str(root / "approved-names.txt"))
    return root


@pytest.fixture
def run(throwaway: Path) -> Run:
    """Run a command in the throwaway folder, with a time limit; refuse outside the guard."""

    def _run(
        *args: str | Path, cwd: Path | None = None, stdin: str | None = None
    ) -> subprocess.CompletedProcess[str]:
        where = (cwd or throwaway).resolve()
        assert where.is_relative_to(throwaway), "commands run only in the throwaway folder"
        assert os.environ["GIT_CONFIG_GLOBAL"] == os.devnull, "the throwaway guard is not active"
        command = [str(arg) for arg in args]
        if command[0] in {"git", "exiftool"}:
            found = shutil.which(command[0])
            assert found is not None, f"the tests need {command[0]} on PATH"
            command[0] = found
        elif command[0].endswith(".py"):
            command = [sys.executable, "-B", *command]
        return subprocess.run(
            command,
            cwd=where,
            input=stdin,
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
            check=False,
        )

    return _run
