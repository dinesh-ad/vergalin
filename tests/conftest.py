"""The throwaway-repository guard that every test runs under (engineering-practices standard 6.11).

Each test runs in its own folder under the system temp folder, inside no repository, with
GIT_CEILING_DIRECTORIES at its parent, the global and system git config kept out, and git's own
variables (a hook exports GIT_INDEX_FILE and others) removed. Both names lists point at fake files
in that folder, so no test reads the maintainer's lists.
"""

import os
import re
import shutil
import subprocess
import sys
from collections.abc import Callable
from html.parser import HTMLParser
from pathlib import Path
from typing import override

import pytest

TIMEOUT = 60  # seconds for one command (standard 4.4)

type Run = Callable[..., subprocess.CompletedProcess[str]]
type TamilOutside = Callable[[str], list[str]]

TAMIL = re.compile(r"[\u0b80-\u0bff]")
VOID = frozenset(
    {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "wbr"}
)


class LangCheck(HTMLParser):
    """Every Tamil character, in text or in an attribute, and the language it sits under."""

    def __init__(self) -> None:
        super().__init__()
        self.stack: list[tuple[str, str | None]] = []
        self.outside: list[str] = []
        self.in_head_text = False

    def lang(self) -> str | None:
        return next((lang for _, lang in reversed(self.stack) if lang is not None), None)

    @override
    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        own = dict(attrs).get("lang")
        lang = own if own is not None else self.lang()
        for name, value in attrs:
            if value and TAMIL.search(value) and (lang != "ta" or tag in {"meta", "title"}):
                self.outside.append(f"<{tag} {name}>: {value[:30]}")
        if tag not in VOID:
            self.stack.append((tag, own))
        self.in_head_text = tag == "title"

    @override
    def handle_endtag(self, tag: str) -> None:
        while self.stack:
            if self.stack.pop()[0] == tag:
                break
        self.in_head_text = False

    @override
    def handle_data(self, data: str) -> None:
        if TAMIL.search(data) and (self.lang() != "ta" or self.in_head_text):
            self.outside.append(data.strip()[:30])


@pytest.fixture
def tamil_outside() -> TamilOutside:
    """Every Tamil word in a page that a screen reader would not read in Tamil (WCAG 3.1.2): text
    or an attribute outside lang="ta", or any Tamil in the title or a meta element."""

    def _outside(html: str) -> list[str]:
        check = LangCheck()
        check.feed(html)
        return check.outside

    return _outside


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
