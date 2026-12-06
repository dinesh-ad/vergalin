#!/usr/bin/env python3
"""Refuse a family name in this repository unless it is part of an approved ancestor's whole name.

The names are in two lists that the maintainer keeps outside the repository, one name per line,
and only LISTS below says where they are:
- the family names: each is refused wherever it appears;
- the approved ancestors: a family name passes only inside one of these names, matched whole.
Text and names are compared after Unicode NFC normalisation and case folding. Between the words of
a name, any run of spaces, "-" or "_" matches any other. A name matches only as whole words: the
character on each side must not be a letter, a mark or a digit (Unicode categories L, M and N), so
a Tamil vowel sign, which is a mark, continues a word. The check fails closed when a list cannot be
read or the family list holds no name. It never prints a name: a finding says only where, and
every name in a printed path is masked. Each list's environment variable replaces its path (the
tests point both at fake lists). Every name is searched for in every line: time O(text x names).

Usage:
  check-family-names.py files            every tracked or staged file (as staged) and its path
  check-family-names.py message <file>   a commit message
  check-family-names.py history          every path, file and message in the history of HEAD
"""

import itertools
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path
from typing import Final, NoReturn

# The one place that names the two lists: the environment variable that replaces each path, and
# the path. The family list may be a link to a list the maintainer keeps for other records.
LISTS: Final = {
    "family": ("VERGALIN_FAMILY_NAMES", "~/.config/vergalin/family-names.txt"),
    "approved": ("VERGALIN_APPROVED_NAMES", "~/.config/vergalin/approved-ancestor-names.txt"),
}
MODES: Final = frozenset({"files", "message", "history"})
GIT_TIMEOUT: Final = 120  # seconds for one git command (standard 4.4)
SEPARATORS: Final = re.compile(r"[\s_-]+")
WORD_CATEGORIES: Final = frozenset("LMN")  # letters, marks and digits continue a word

type Span = tuple[int, int]


def fail(message: str) -> NoReturn:
    """Print the reason and exit 1."""
    print(f"family-names: {message}", file=sys.stderr)
    sys.exit(1)


def normal(text: str) -> str:
    """Normalise to NFC, fold case, and NFC again: folding can leave a sequence decomposed."""
    return unicodedata.normalize("NFC", unicodedata.normalize("NFC", text).casefold())


def load(kind: str) -> list[re.Pattern[str]]:
    """Return one pattern per name on the list; fail closed when it cannot be read."""
    variable, default = LISTS[kind]
    path = Path(os.environ.get(variable) or default).expanduser()
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError, UnicodeError:
        fail(f"the {kind} list {path} cannot be read; the maintainer creates it (CONTRIBUTING.md)")
    patterns = []
    for line in lines:
        words = [re.escape(word) for word in SEPARATORS.split(normal(line)) if word]
        if words:
            patterns.append(re.compile(SEPARATORS.pattern.join(words)))
    return patterns


def at_edge(text: str, index: int) -> bool:
    """Tell whether index is outside the text or its character does not continue a word."""
    if not 0 <= index < len(text):
        return True
    return unicodedata.category(text[index])[0] not in WORD_CATEGORIES


def spans(patterns: list[re.Pattern[str]], text: str) -> list[Span]:
    """Return every whole-word match of every pattern, overlapping ones included."""
    found = []
    for pattern in patterns:
        start = 0
        while (match := pattern.search(text, start)) is not None:
            if at_edge(text, match.start() - 1) and at_edge(text, match.end()):
                found.append(match.span())
            start = match.start() + 1
    return found


class Names:
    """The two lists, and what they refuse in a piece of text."""

    def __init__(self) -> None:
        """Load both lists; fail closed when the family list holds no name."""
        self.family = load("family")
        self.approved = load("approved")
        if not self.family:
            fail("the family list holds no name")

    def refused(self, text: str) -> bool:
        """Tell whether the text holds a family name outside every approved whole name."""
        line = normal(text)
        allowed = spans(self.approved, line)
        return any(
            not any(start <= s and e <= end for start, end in allowed)
            for s, e in spans(self.family, line)
        )

    def mask(self, text: str) -> str:
        """Return the text with every name in it, approved or not, replaced by <name>."""
        base = unicodedata.normalize("NFC", text)
        line = normal(text)
        if len(line) != len(base):
            return "<a path>"  # case folding changed the length, so positions do not carry over
        hidden = sorted(spans(self.family, line) + spans(self.approved, line))
        out: list[str] = []
        position = 0
        for start, end in hidden:
            if end <= position:
                continue
            out.append(base[position : max(start, position)] + "<name>")
            position = end
        return "".join(out) + base[position:]


def call_git(*args: str, data: bytes | None = None) -> subprocess.CompletedProcess[bytes]:
    """Run git from PATH with fixed arguments, no shell and a time limit."""
    git_path = shutil.which("git")
    if git_path is None:
        fail("git is not on PATH")
    return subprocess.run(  # noqa: S603  # git from shutil.which, no shell, fixed arguments
        [git_path, *args], input=data, capture_output=True, check=False, timeout=GIT_TIMEOUT
    )


def run_git(*args: str, data: bytes | None = None) -> bytes:
    """Return the standard output of a git command that must succeed."""
    result = call_git(*args, data=data)
    if result.returncode:
        # git's own message is not printed: it could quote a path that holds a name.
        fail(f"git {args[0]} failed with exit code {result.returncode}")
    return result.stdout


def read_blobs(ids: list[str]) -> list[bytes | None]:
    """Return the given blobs by object id, None for a missing one."""
    if not ids:
        return []
    out = run_git("cat-file", "--batch", data="".join(oid + "\n" for oid in ids).encode())
    blobs: list[bytes | None] = []
    pos = 0
    for _ in ids:
        end = out.index(b"\n", pos)
        header = out[pos:end].split()
        if header[-1] == b"missing":
            blobs.append(None)
            pos = end + 1
            continue
        size = int(header[2])
        blobs.append(out[end + 1 : end + 1 + size])
        pos = end + 1 + size + 1
    return blobs


def hit_lines(names: Names, data: bytes) -> list[int]:
    """Return the lines that hold a refused name, by number; a binary file has none."""
    if b"\0" in data[:8192]:
        return []
    text = data.decode("utf-8", errors="replace")
    return [number for number, line in enumerate(text.splitlines(), 1) if names.refused(line)]


def check_files(names: Names) -> list[str]:
    """Check every tracked or staged path, and its content as staged."""
    entries = []
    for record in run_git("ls-files", "-s", "-z").decode().split("\0"):
        if record:
            meta, path = record.split("\t", 1)
            mode, oid, _ = meta.split()
            if mode != "160000":  # a submodule's commit, not a file
                entries.append((oid, path))
    found = [
        f"{names.mask(p)}: the path holds a family name" for _, p in entries if names.refused(p)
    ]
    for (_, path), blob in zip(entries, read_blobs([oid for oid, _ in entries]), strict=True):
        if blob is not None:
            found += [f"{names.mask(path)}:{n}: a family name" for n in hit_lines(names, blob)]
    return found


def check_message(names: Names, message_file: str) -> list[str]:
    """Check the commit message in the given file."""
    data = Path(message_file).read_bytes()
    return [f"commit message line {n}: a family name" for n in hit_lines(names, data)]


def check_history(names: Names) -> list[str]:
    """Check every message, path and file content reachable from HEAD."""
    if call_git("rev-parse", "--verify", "-q", "HEAD").returncode:
        return []
    found: list[str] = []
    log = run_git("log", "--format=%h%x00%B%x00", "HEAD").decode("utf-8", errors="replace")
    fields = log.split("\0")[:-1]
    for commit, body in itertools.batched(fields, 2, strict=True):  # (hash, message) pairs
        found += [
            f"commit {commit.strip()} message line {n}: a family name"
            for n in hit_lines(names, body.encode())
        ]
    # Each commit's changed paths, so a path is seen even when its content was seen in another
    # commit.
    changed = run_git("log", "--format=", "--name-only", "-z", "--no-renames", "-m", "HEAD")
    paths = sorted({p for p in changed.decode("utf-8", errors="replace").split("\0") if p.strip()})
    found += [
        f"{names.mask(p.strip())} (in history): the path holds a family name"
        for p in paths
        if names.refused(p.strip())
    ]
    objects = run_git("rev-list", "--objects", "HEAD").decode("utf-8", errors="replace")
    named = [line.split(" ", 1) for line in objects.splitlines() if " " in line]
    kinds = run_git(
        "cat-file",
        "--batch-check=%(objecttype)",
        data="".join(o + "\n" for o, _ in named).encode(),
    )
    blobs = [
        (oid, path)
        for (oid, path), kind in zip(named, kinds.decode().split(), strict=True)
        if kind == "blob"
    ]
    for (_, path), blob in zip(blobs, read_blobs([oid for oid, _ in blobs]), strict=True):
        if blob is not None:
            found += [
                f"{names.mask(path)}:{n} (in history): a family name"
                for n in hit_lines(names, blob)
            ]
    return found


def main(argv: list[str]) -> int:
    """Run the check the first argument names."""
    if not argv or argv[0] not in MODES or (argv[0] == "message") != (len(argv) == 2):
        fail("usage: check-family-names.py files | message <file> | history")
    names = Names()
    if argv[0] == "files":
        found = check_files(names)
    elif argv[0] == "message":
        found = check_message(names, argv[1])
    else:
        found = check_history(names)
    for line in found:
        print(line, file=sys.stderr)
    if found:
        fail(
            f"{len(found)} place(s) hold a family name that is not an approved ancestor's;"
            " remove it (the name is not printed)"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
