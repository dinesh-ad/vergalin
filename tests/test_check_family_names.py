"""scripts/check-family-names.py, run as the hooks run it, in throwaway repositories.

The names here are made up; the maintainer's lists are never read (conftest.py points the check at
fake lists). Every result is also checked for the rule that the check never prints a name.
"""

import subprocess
import unicodedata
from collections.abc import Callable
from pathlib import Path

import pytest

GUARD = Path(__file__).resolve().parents[1] / "scripts" / "check-family-names.py"
TAMIL = "ஞொழ்வெ"  # made up: ends with a vowel sign, and its second letter decomposes under NFD
FAMILY = ("Zorbin Quell", "Varnak", TAMIL)
APPROVED = ("Varnak Ollo",)
type Run = Callable[..., subprocess.CompletedProcess[str]]


@pytest.fixture
def repo(throwaway: Path, run: Run) -> Path:
    (throwaway / "family-names.txt").write_text("\n".join(FAMILY) + "\n\n", encoding="utf-8")
    (throwaway / "approved-names.txt").write_text("\n".join(APPROVED) + "\n", encoding="utf-8")
    assert run("git", "init", "-q", "repo").returncode == 0
    return throwaway / "repo"


def commit(run: Run, repo: Path, files: dict[str, str | None], message: str = "Change") -> None:
    for path, text in files.items():
        if text is None:
            assert run("git", "rm", "-q", path, cwd=repo).returncode == 0
        else:
            (repo / path).write_text(text, encoding="utf-8")
            assert run("git", "add", path, cwd=repo).returncode == 0
    assert run("git", "commit", "-q", "-m", message, cwd=repo).returncode == 0


def guard(run: Run, repo: Path, *args: str | Path) -> tuple[int, str]:
    result = run(GUARD, *args, cwd=repo)
    output = (result.stdout + result.stderr).casefold()
    words = {word.casefold() for name in FAMILY + APPROVED for word in name.split()}
    assert not {word for word in words if word in output}, "the check printed a name"
    return result.returncode, output


def staged(run: Run, repo: Path, text: str, path: str = "notes.md") -> tuple[int, str]:
    (repo / path).write_text("first line\n" + text + "\n", encoding="utf-8")
    assert run("git", "add", path, cwd=repo).returncode == 0
    return guard(run, repo, "files")


def test_a_missing_family_list_fails_closed(repo: Path, run: Run) -> None:
    (repo.parent / "family-names.txt").unlink()
    code, output = guard(run, repo, "files")
    assert (code, "family list" in output, "cannot be read" in output) == (1, True, True)


def test_a_family_list_without_a_name_fails_closed(repo: Path, run: Run) -> None:
    (repo.parent / "family-names.txt").write_text("\n  \n - \n")
    code, output = guard(run, repo, "files")
    assert (code, "holds no name" in output) == (1, True)


def test_a_missing_approved_list_fails_closed(repo: Path, run: Run) -> None:
    (repo.parent / "approved-names.txt").unlink()
    code, output = guard(run, repo, "files")
    assert (code, "approved list" in output, "cannot be read" in output) == (1, True, True)


def test_an_empty_approved_list_approves_nothing(repo: Path, run: Run) -> None:
    (repo.parent / "approved-names.txt").write_text("")
    assert staged(run, repo, "no name here")[0] == 0
    assert staged(run, repo, "Varnak Ollo")[0] == 1


@pytest.mark.parametrize(
    "text",
    ["zorbin quell", "ZORBIN-QUELL", "Zorbin_Quell", "Zorbin \t Quell", "(varnak).", "x-varnak"],
)
def test_a_name_in_any_case_and_separator_is_refused(repo: Path, run: Run, text: str) -> None:
    code, output = staged(run, repo, text)
    assert (code, "notes.md:2: a family name" in output) == (1, True)


@pytest.mark.parametrize("text", ["Zorbinquell", "varnaks", "zorbin.quell", "avarnak"])
def test_a_longer_word_or_another_separator_is_not_a_name(repo: Path, run: Run, text: str) -> None:
    assert staged(run, repo, text)[0] == 0


def test_a_tamil_name_is_refused_in_either_normal_form(repo: Path, run: Run) -> None:
    decomposed = unicodedata.normalize("NFD", TAMIL)
    assert decomposed != TAMIL
    assert staged(run, repo, f"இது {decomposed}.")[0] == 1


@pytest.mark.parametrize("text", [TAMIL + "ன்", "கா" + TAMIL])
def test_a_tamil_mark_or_letter_beside_a_name_makes_a_longer_word(
    repo: Path, run: Run, text: str
) -> None:
    # A vowel sign is a mark, not \w: a check built on \w would refuse the second text.
    assert staged(run, repo, text)[0] == 0


@pytest.mark.parametrize("text", ["Varnak Ollo", "VARNAK-ollo", "(varnak_Ollo)"])
def test_an_approved_whole_name_passes(repo: Path, run: Run, text: str) -> None:
    assert staged(run, repo, text)[0] == 0


@pytest.mark.parametrize("text", ["Varnak", "Varnak Ollox", "Ollo Varnak", "Varnak Ollo, Varnak"])
def test_a_family_name_outside_a_whole_approved_name_is_refused(
    repo: Path, run: Run, text: str
) -> None:
    assert staged(run, repo, text)[0] == 1


def test_a_name_in_a_path_is_refused_and_masked(repo: Path, run: Run) -> None:
    code, output = staged(run, repo, "clean", path="about-zorbin-quell.md")
    assert (code, "about-<name>.md: the path holds a family name" in output) == (1, True)


def test_the_staged_content_is_checked_not_the_working_tree(repo: Path, run: Run) -> None:
    assert staged(run, repo, "clean")[0] == 0
    (repo / "notes.md").write_text("Varnak\n")
    assert guard(run, repo, "files")[0] == 0
    assert run("git", "add", "notes.md", cwd=repo).returncode == 0
    (repo / "notes.md").write_text("clean\n")
    assert guard(run, repo, "files")[0] == 1


def test_a_commit_message_with_a_name_is_refused(repo: Path, run: Run) -> None:
    message = repo.parent / "message.txt"
    message.write_text("Add the page\n\nAbout Zorbin Quell.\n")
    code, output = guard(run, repo, "message", message)
    assert (code, "commit message line 3: a family name" in output) == (1, True)
    message.write_text("Add the page about Varnak Ollo\n")
    assert guard(run, repo, "message", message)[0] == 0


def test_history_finds_a_removed_file_an_old_message_and_a_path_renamed_back(
    repo: Path, run: Run
) -> None:
    commit(run, repo, {"a.md": "clean\n"})
    assert guard(run, repo, "history")[0] == 0
    commit(run, repo, {"b.md": "varnak\n"}, message="Add b")
    commit(run, repo, {"b.md": None}, message="Remove b")
    commit(run, repo, {"c.md": "clean\n"}, message="Notes on zorbin quell")
    code, output = guard(run, repo, "history")
    assert code == 1
    assert "b.md:1 (in history): a family name" in output
    assert "message line 1: a family name" in output
    # A path whose only content was already seen under another path is still checked.
    for to, back in (("a.md", "zorbin-quell.md"), ("zorbin-quell.md", "a.md")):
        assert run("git", "mv", to, back, cwd=repo).returncode == 0
        assert run("git", "commit", "-q", "-m", "Rename", cwd=repo).returncode == 0
    assert "<name>.md (in history): the path holds a family name" in guard(run, repo, "history")[1]


def test_an_empty_repository_has_no_history_to_check(repo: Path, run: Run) -> None:
    assert guard(run, repo, "history")[0] == 0


def test_the_hooks_run_at_commit_message_and_push_but_not_in_ci() -> None:
    config = (GUARD.parents[1] / ".pre-commit-config.yaml").read_text()
    for mode, stage in (
        ("files", "pre-commit"),
        ("message", "commit-msg"),
        ("history", "pre-push"),
    ):
        block = config.split(f"scripts/check-family-names.py {mode}\n", 1)[1].split(
            "\n      - ", 1
        )[0]
        assert f"stages: [{stage}]" in block, f"the {mode} hook does not run at {stage} only"
