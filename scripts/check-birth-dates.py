#!/usr/bin/env python3
"""Refuse a full birth date in anything we write: files, commit messages, pull request text.

No one's birth date is ever disclosed, only the year, so a full date (privacy_patterns.py) within
forty characters of a birth word is refused: a word for being born, a birthday, or a date of birth,
in English or Tamil. A full date with a year before 2025 is refused with or without one, since the
family's birthdays are all earlier and the dates of our own documents are not; a year of two
figures is also how a version reads, so it counts only near a birth word. Other dates are allowed.

Each made-up date in SHOWN passes under tests/, which must show each form, and nowhere else. Before
2025 alone, a citation's line in a file may end with a marker, "allowed-date:" and why, and the
files pyproject.toml lists (tool.birth-dates, not-ours: generated or verbatim text) pass.

A finding says where and the rule, never the text. Binary files are left alone; a path is read as
text is, and never printed when it is the finding. The same file, byte for byte, checks the
family's own data; each copy's tests hold its sha256.

Usage:
  check-birth-dates.py files            every tracked or staged file (as staged) and its path
  check-birth-dates.py message <file>   a commit message
  check-birth-dates.py pull-request     the commits in BASE_SHA..HEAD_SHA, PR_TITLE and PR_BODY
"""

import os
import re
import shutil
import subprocess
import sys
import tomllib
from collections.abc import Iterator
from pathlib import Path
from typing import Final, NoReturn

from privacy_patterns import FULL_DATE

# The words, whole: a letter before one or after it makes another word. "b." only before a space or
# a figure, and not inside an address.
WORD: Final = re.compile(
    r"(?<![a-z])(?:(?:actual)?born|births?|birth[ _-]?(?:days?|dates?)|dob|d\.o\.b\.?)(?![a-z])"
    r"|(?<![\w.@])b\.(?=[\s\d])"
    r"|பிறந்த|பிறப்பு",
    re.IGNORECASE,
)
NEAR: Final = 40
EXAMPLES = "12 March 1990|March 12, 1990|12/03/1990|12.3.90|1990-03-12"  # allowed-date: made-up
SHOWN: Final = frozenset(EXAMPLES.split("|"))
YEAR: Final = re.compile(r"(?<!\d)\d{4}(?!\d)")
FIRST_YEAR: Final = 2025
MARKED: Final = re.compile(r".*\ballowed-date: +\w")  # from the date's end, on its line
TESTS: Final = "tests/"
NEAR_RULE: Final = "a full date near a birth word; write the year only"
EARLY_RULE: Final = "a full date before 2025; write the year only"
DEPENDABOT_LOGIN: Final = "dependabot[bot]"
DEPENDABOT_EMAIL: Final = "49699333+dependabot[bot]@users.noreply.github.com"
GIT_TIMEOUT: Final = 120  # seconds for one git command (standard 4.4)


def fail(message: str) -> NoReturn:
    """Print the reason and exit 1."""
    print(f"birth-dates: {message}", file=sys.stderr)
    sys.exit(1)


def is_early(date: str) -> bool:
    """Say whether a date has a year of four figures before FIRST_YEAR."""
    year = YEAR.search(date)
    return year is not None and int(year.group()) < FIRST_YEAR


def findings(
    text: str, *, shown: bool = False, marks: bool = False, early: bool = True
) -> list[tuple[int, str]]:
    """Return each line that starts a refused date, and its rule.

    Those shown may pass; `marks` lets a marked line hold an early date, and `early` refuses one.
    """
    words = [match.span() for match in WORD.finditer(text)]
    found = []
    for date in FULL_DATE.finditer(text):
        if shown and date.group() in SHOWN:
            continue
        if any(max(start - date.end(), date.start() - end) <= NEAR for start, end in words):
            rule = NEAR_RULE
        elif early and is_early(date.group()) and not (marks and MARKED.match(text, date.end())):
            rule = EARLY_RULE
        else:
            continue
        finding = (text.count("\n", 0, date.start()) + 1, rule)
        if finding not in found:
            found.append(finding)
    return found


def rules(text: str) -> list[str]:
    """Return the rules a path, or a text without marks, breaks, each once."""
    return list(dict.fromkeys(rule for _, rule in findings(text)))


def run_git(*args: str, data: bytes | None = None) -> bytes:
    """Return a git command's output: from PATH, fixed arguments, no shell, a time limit."""
    git = shutil.which("git")
    if git is None:
        fail("git is not on PATH")
    result = subprocess.run(  # noqa: S603  # git from shutil.which, no shell, fixed arguments
        [git, *args], input=data, capture_output=True, check=False, timeout=GIT_TIMEOUT
    )
    if result.returncode:
        # git's own message is not printed: it could quote what a file or a message holds.
        fail(f"git {args[0]} failed with exit code {result.returncode}")
    return result.stdout


def staged_files() -> Iterator[tuple[str, bytes]]:
    """Yield every tracked or staged file's path and its content as staged; no submodule."""
    paths: list[tuple[str, str]] = []
    for entry in run_git("ls-files", "--stage", "-z").split(b"\0"):
        if entry and not entry.startswith(b"160000 "):
            about, _, raw = entry.partition(b"\t")
            paths.append((raw.decode("utf-8", errors="replace"), about.split()[1].decode()))
    ids = "".join(f"{id_}\n" for _, id_ in paths).encode()
    out, at = run_git("cat-file", "--batch", data=ids), 0
    for path, _ in paths:
        end = out.index(b"\n", at)
        size = int(out[at:end].split()[2])
        yield path, out[end + 1 : end + 1 + size]
        at = end + 1 + size + 1


def check_files() -> list[tuple[str, str]]:
    """Return where a tracked or staged file, or its path, holds a refused date, and the rule."""
    files = list(staged_files())
    settings = tomllib.loads(dict(files).get("pyproject.toml", b"").decode("utf-8"))
    not_ours = settings.get("tool", {}).get("birth-dates", {}).get("not-ours", [])
    found: list[tuple[str, str]] = []
    for path, data in files:
        found += [("a path", rule) for rule in rules(path)]
        if b"\0" not in data:
            text = data.decode("utf-8", errors="replace")
            shown, early = path.startswith(TESTS), path not in not_ours
            lines = findings(text, shown=shown, marks=True, early=early)
            found += [(f"{path}:{line}", rule) for line, rule in lines]
    return found


def check_message(path: Path) -> list[tuple[str, str]]:
    """Return the lines of a commit message that hold a refused date, and the rule."""
    text = path.read_text(encoding="utf-8", errors="replace")
    return [(f"the commit message:{line}", rule) for line, rule in findings(text)]


def check_pull_request() -> list[tuple[str, str]]:
    """Return what of a pull request holds a refused date; Dependabot's own text is not ours."""
    base, head = os.environ["BASE_SHA"], os.environ["HEAD_SHA"]
    bot = os.environ.get("PR_AUTHOR") == DEPENDABOT_LOGIN
    found: list[tuple[str, str]] = []
    log = run_git("log", "--format=%H%x1f%ae%x1f%B%x1e", f"{base}..{head}")
    for record in log.decode("utf-8", errors="replace").split("\x1e"):
        if not record.strip():
            continue
        sha, author, message = record.lstrip("\n").split("\x1f", 2)
        if not (bot and author == DEPENDABOT_EMAIL):
            found += [(f"commit {sha[:12]}", rule) for rule in rules(message)]
    if not bot:
        for label, variable in (("title", "PR_TITLE"), ("description", "PR_BODY")):
            found += [(label, rule) for rule in rules(os.environ.get(variable, ""))]
    return found


def main(argv: list[str]) -> int:
    """Check what the mode names."""
    match argv:
        case ["files"]:
            found = check_files()
        case ["message", path]:
            found = check_message(Path(path))
        case ["pull-request"] if os.environ.get("BASE_SHA") and os.environ.get("HEAD_SHA"):
            found = check_pull_request()
        case _:
            print("usage: check-birth-dates.py files | message <file>", file=sys.stderr)
            print(
                "       check-birth-dates.py pull-request, with BASE_SHA and HEAD_SHA",
                file=sys.stderr,
            )
            return 2
    for where, rule in found:
        print(f"birth-dates: {where}: {rule}", file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
