"""scripts/check-birth-dates.py and the full-date pattern, run as the hooks and CI run them.

Every date here is made up. A finding never shows what it matched.
"""

import hashlib
import subprocess
import tomllib
from collections.abc import Callable
from pathlib import Path

import pytest
from privacy_patterns import FULL_DATE

CHECK = Path(__file__).resolve().parents[1] / "scripts" / "check-birth-dates.py"
type Run = Callable[..., subprocess.CompletedProcess[str]]

# The check lets these through under tests/ only, since the tests must show each form.
SHOWN = ["12 March 1990", "March 12, 1990", "12/03/1990", "12.3.90", "1990-03-12"]
# Forms no file may hold, tests included; the year is apart, so this file holds none of them.
YEAR = 1985
OTHERS = [
    f"7 April {YEAR}",
    f"7th of April, {YEAR}",
    f"April 7th {YEAR}",
    f"Apr 7 {YEAR}",
    f"7-Apr-{YEAR}",
    f"{YEAR} April 7",
    f"{YEAR}, Apr. 7th",
    f"07/04/{YEAR}",
    "7.4.85",
    f"7-4-{YEAR}",
    f"{YEAR}/4/7",
]
DAY = "2026-12-02"  # a day like any other, as a decision has
ENGLISH_MONTHS = [
    "ஜனவரி",
    "பிப்ரவரி",
    "மார்ச்",
    "ஏப்ரல்",
    "மே",
    "ஜூன்",
    "ஜூலை",
    "ஆகஸ்ட்",
    "செப்டம்பர்",
    "அக்டோபர்",
    "நவம்பர்",
    "டிசம்பர்",
]
TAMIL_MONTHS = [
    "தை",
    "மாசி",
    "பங்குனி",
    "சித்திரை",
    "வைகாசி",
    "ஆனி",
    "ஆடி",
    "ஆவணி",
    "புரட்டாசி",
    "ஐப்பசி",
    "கார்த்திகை",
    "மார்கழி",
]
WORDS = [
    "born",
    "Born",
    "birth",
    "births",
    "birthday",
    "birthdate",
    "birthDate",
    "birth_date",
    "birth date",
    "date of birth",
    "dob",
    "DOB",
    "d.o.b.",
    "actualBorn",
    "b.",
    "பிறந்த",
    "பிறப்பு",
    "பிறந்தநாள்",
]


# The pattern


@pytest.mark.parametrize("date", [*SHOWN, *OTHERS])
def test_the_pattern_knows_every_form(date: str) -> None:
    assert FULL_DATE.search(f"It was {date} then")
    assert FULL_DATE.search(date)


@pytest.mark.parametrize("month", [*ENGLISH_MONTHS, *TAMIL_MONTHS])
def test_the_pattern_knows_every_tamil_month_beside_a_day_and_a_year(month: str) -> None:
    for date in (
        f"7 {month} 1985",
        f"07-{month}-1985",
        f"{month} 7, 1985",
        f"1985 {month} 7",
        f"7, {month}, 1985",
        f"7.{month}.1985",
        f"({month} 7, 1985)",
    ):
        assert FULL_DATE.search(f"முன் {date} பின்"), date


def test_there_are_twelve_of_each_kind_of_month() -> None:
    assert len(set(ENGLISH_MONTHS)) == len(set(TAMIL_MONTHS)) == 12


@pytest.mark.parametrize(
    "text",
    [
        "7 மேலும் 1985",  # மே inside another word
        "மேமே 7, 1985",
        "xமே 7, 1985",
        "7 ஆடிய 1985",  # ஆடி inside another word
        "7 தைப்பொங்கல் 1985",
        "7 ஆனிப்பொன் 1985",
        "7 மாசிமகம் 1985",
        "மே 1985",
        "7 மே",
        "ஆடி 7",
        "1985 ஆடி",
        "17 மேலும் 4 1985",
        "10 மார்ச் 12345",  # no year
        "1985",
        "Born 1985",
        "7 of 1985",
        "April 1985",
        "1985 to 2001",
        "v1.24.2",
        "2026",
        "maybe 7 may-trees 1985",
    ],
)
def test_the_pattern_leaves_other_text_alone(text: str) -> None:
    assert not FULL_DATE.search(text)


def test_a_day_of_one_or_two_digits_only() -> None:
    assert not FULL_DATE.search("123 மார்ச் 1985")
    assert not FULL_DATE.search("மார்ச் 7, 19855")


# The check


@pytest.fixture
def repo(throwaway: Path, run: Run) -> Path:
    assert run("git", "init", "-q", "repo").returncode == 0
    return throwaway / "repo"


def check(run: Run, repo: Path, *args: str | Path, hidden: str = "") -> tuple[int, str]:
    result = run(CHECK, *args, cwd=repo)
    if hidden:
        assert hidden not in result.stdout + result.stderr, "the check printed the date"
    return result.returncode, result.stderr


def staged(
    run: Run, repo: Path, text: str, path: str = "notes.md", hidden: str = ""
) -> tuple[int, str]:
    (repo / path).parent.mkdir(parents=True, exist_ok=True)
    (repo / path).write_text(f"first line\n{text}\n", encoding="utf-8")
    assert run("git", "add", path, cwd=repo).returncode == 0
    return check(run, repo, "files", hidden=hidden)


def found(where: str, rule: str = "near a birth word") -> str:
    return f"birth-dates: {where}: a full date {rule}; write the year only\n"


EARLY = "before 2025"


@pytest.mark.parametrize("date", [*SHOWN, *OTHERS])
def test_a_full_date_near_a_birth_word_is_refused_in_every_form(
    run: Run, repo: Path, date: str
) -> None:
    for text in (f"Someone, born {date}", f"{date} (birthday)"):
        assert staged(run, repo, text, hidden=date) == (1, found("notes.md:2"))


@pytest.mark.parametrize("word", WORDS)
def test_every_birth_word_counts_on_either_side(run: Run, repo: Path, word: str) -> None:
    texts = [f"x {word} {OTHERS[0]}", f"{OTHERS[0]} {word} x"]
    if word != "b.":  # a word only before a space or a figure
        texts.append(f'"{word}": "{OTHERS[0]}"')
    for text in texts:
        assert staged(run, repo, text)[0] == 1, text


@pytest.mark.parametrize("month", [ENGLISH_MONTHS[4], TAMIL_MONTHS[6]])
def test_a_tamil_date_near_a_birth_word_is_refused(run: Run, repo: Path, month: str) -> None:
    text = f"பிறந்தநாள் 7 {month} 1985"
    assert staged(run, repo, text, hidden=month) == (1, found("notes.md:2"))


@pytest.mark.parametrize(
    "text",
    [
        f"Date: {DAY}",
        f"Read {DAY} in the documentation",
        f"Decided on {DAY}",
        "born 1985, about 1910 to 1980",
        f"a@b.c {DAY}",
        f"stubborn {DAY}",
        f"reborn {DAY}",
        f"newborns {DAY}",
        f"adobe {DAY}",
        f"birthplace {DAY}",
        f"born {'x' * 60} {DAY}",
        f"{DAY} {'x' * 60} born",
    ],
)
def test_other_dates_and_other_words_are_allowed(run: Run, repo: Path, text: str) -> None:
    assert staged(run, repo, text) == (0, "")


@pytest.mark.parametrize("gap", [39, 40])
def test_forty_characters_away_is_near(run: Run, repo: Path, gap: int) -> None:
    assert staged(run, repo, f"born{'.' * gap}{OTHERS[0]}")[0] == 1
    assert staged(run, repo, f"{OTHERS[0]}{'.' * gap}born")[0] == 1


def test_forty_one_characters_away_is_not(run: Run, repo: Path) -> None:
    assert staged(run, repo, f"born{'.' * 41}{DAY}") == (0, "")
    assert staged(run, repo, f"{DAY}{'.' * 41}born") == (0, "")


def test_a_word_on_the_line_before_or_after_counts(run: Run, repo: Path) -> None:
    assert staged(run, repo, f"born\n{OTHERS[0]}") == (1, found("notes.md:3"))
    assert staged(run, repo, f"{OTHERS[0]}\nborn") == (1, found("notes.md:2"))


def test_every_finding_is_named_once_by_line(run: Run, repo: Path) -> None:
    text = f"born {OTHERS[0]}, born {OTHERS[1]}\n\nborn {OTHERS[2]}"
    assert staged(run, repo, text) == (1, found("notes.md:2") + found("notes.md:4"))


def test_the_made_up_dates_pass_under_tests_only(run: Run, repo: Path) -> None:
    for date in SHOWN:
        assert staged(run, repo, f"born {date}", "tests/test_x.py") == (0, "")
        assert staged(run, repo, f"born {date}", "docs/tests/x.md")[0] == 1
        assert run("git", "rm", "-qf", "docs/tests/x.md", cwd=repo).returncode == 0
    for date in OTHERS:
        assert staged(run, repo, f"born {date}", "tests/test_x.py")[0] == 1


def test_a_path_is_read_too_and_not_shown(run: Run, repo: Path) -> None:
    dashed = OTHERS[9]
    path = f"born-{dashed}.txt"
    assert staged(run, repo, "nothing", path, hidden=dashed) == (1, found("a path"))


def test_what_is_staged_is_read_not_the_working_copy(run: Run, repo: Path) -> None:
    assert staged(run, repo, f"born {OTHERS[0]}")[0] == 1
    (repo / "notes.md").write_text("born 1985\n", encoding="utf-8")
    assert check(run, repo, "files")[0] == 1
    assert run("git", "add", "notes.md", cwd=repo).returncode == 0
    assert check(run, repo, "files") == (0, "")


def test_a_binary_file_is_left_alone(run: Run, repo: Path) -> None:
    (repo / "x.bin").write_bytes(f"born {OTHERS[0]}".encode() + b"\0")
    assert run("git", "add", "x.bin", cwd=repo).returncode == 0
    assert check(run, repo, "files") == (0, "")


def test_a_commit_message_is_checked(run: Run, repo: Path) -> None:
    message = repo / "message"
    message.write_text(f"Subject\n\nborn {OTHERS[0]}\n", encoding="utf-8")
    assert check(run, repo, "message", message, hidden=OTHERS[0]) == (
        1,
        found("the commit message:3"),
    )
    message.write_text(f"Subject\n\nborn 1985, read {DAY} after much later text here\n")
    assert check(run, repo, "message", message)[0] == 1  # within forty characters
    message.write_text(f"Read {DAY}\n", encoding="utf-8")
    assert check(run, repo, "message", message) == (0, "")
    message.write_text(f"born {SHOWN[0]}\n", encoding="utf-8")
    assert check(run, repo, "message", message)[0] == 1  # a made-up date is for the tests only


# A pull request: its commits, title and description


def commit(run: Run, repo: Path, message: str, author: str | None = None) -> str:
    extra = ("--author", author) if author else ()
    made = run("git", "commit", "-q", "--allow-empty", "-m", message, *extra, cwd=repo)
    assert made.returncode == 0, made.stderr
    return run("git", "rev-parse", "HEAD", cwd=repo).stdout.strip()


@pytest.fixture
def pull(repo: Path, run: Run, monkeypatch: pytest.MonkeyPatch) -> Callable[..., tuple[int, str]]:
    """Run the check on a pull request whose base is the first commit made here."""
    base = commit(run, repo, f"Before: born {OTHERS[0]}")  # history is not rechecked

    def _pull(title: str = "", body: str = "", author: str = "someone") -> tuple[int, str]:
        for name, value in {
            "BASE_SHA": base,
            "HEAD_SHA": run("git", "rev-parse", "HEAD", cwd=repo).stdout.strip(),
            "PR_TITLE": title,
            "PR_BODY": body,
            "PR_AUTHOR": author,
        }.items():
            monkeypatch.setenv(name, value)
        return check(run, repo, "pull-request", hidden=OTHERS[0])

    return _pull


def test_a_good_pull_request_passes(
    pull: Callable[..., tuple[int, str]], run: Run, repo: Path
) -> None:
    commit(run, repo, f"Change, read {DAY}")
    assert pull("A title", f"Years only; merged {DAY}") == (0, "")


def test_its_commits_title_and_description_are_checked(
    pull: Callable[..., tuple[int, str]], run: Run, repo: Path
) -> None:
    sha = commit(run, repo, f"Change\n\nborn {OTHERS[0]}")
    commit(run, repo, "Another")
    assert pull(f"Born {OTHERS[0]}", f"ok\nbirthday {OTHERS[0]}") == (
        1,
        found(f"commit {sha[:12]}") + found("title") + found("description"),
    )


def test_dependabots_own_text_is_left_alone_and_nothing_else_is(
    pull: Callable[..., tuple[int, str]], run: Run, repo: Path
) -> None:
    bot = "dependabot[bot] <49699333+dependabot[bot]@users.noreply.github.com>"
    commit(run, repo, f"Bump, born {OTHERS[0]}", bot)
    assert pull(f"born {OTHERS[0]}", f"born {OTHERS[0]}", "dependabot[bot]") == (0, "")
    assert pull(author="someone")[0] == 1
    sha = commit(run, repo, f"Mine, born {OTHERS[0]}")
    assert pull(author="dependabot[bot]") == (1, found(f"commit {sha[:12]}"))


def test_a_pull_request_without_its_range_fails_closed(
    run: Run, repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("BASE_SHA", raising=False)
    monkeypatch.delenv("HEAD_SHA", raising=False)
    assert check(run, repo, "pull-request")[0] == 2
    monkeypatch.setenv("BASE_SHA", "0" * 40)
    monkeypatch.setenv("HEAD_SHA", "0" * 40)
    assert check(run, repo, "pull-request")[0] == 1


def test_outside_a_repository_it_fails_closed(run: Run, throwaway: Path) -> None:
    assert check(run, throwaway, "files")[0] == 1


def test_a_wrong_call_is_refused(run: Run, repo: Path) -> None:
    for args in ((), ("other",), ("message",), ("files", "x")):
        assert check(run, repo, *args)[0] == 2


# A full date before 2025, birth word or not


@pytest.mark.parametrize("date", [d for d in OTHERS if str(YEAR) in d])
def test_a_full_date_before_2025_needs_no_birth_word(run: Run, repo: Path, date: str) -> None:
    assert staged(run, repo, f"Read {date}", hidden=date) == (1, found("notes.md:2", EARLY))


@pytest.mark.parametrize("month", [ENGLISH_MONTHS[4], TAMIL_MONTHS[6]])
def test_a_tamil_date_before_2025_needs_no_birth_word(run: Run, repo: Path, month: str) -> None:
    text = f"7 {month} {YEAR}"
    assert staged(run, repo, text, hidden=month) == (1, found("notes.md:2", EARLY))


@pytest.mark.parametrize(
    ("year", "refused"), [(1, True), (1000, True), (2024, True), (2025, False), (2026, False)]
)
def test_the_last_refused_year_is_2024(run: Run, repo: Path, year: int, refused: bool) -> None:
    for text in (f"Read {year:04}-12-31", f"31/12/{year:04}", f"31 December {year:04}"):
        assert (staged(run, repo, text)[0] == 1) == refused, text


def test_a_two_figure_year_needs_a_birth_word(run: Run, repo: Path) -> None:
    assert staged(run, repo, "Python 3.14.10, 1.2.24 and 7.4.85") == (0, "")


def test_a_date_near_a_word_is_named_once_by_the_word(run: Run, repo: Path) -> None:
    text = f"born {OTHERS[0]}\n{'x' * 60}\nread {OTHERS[0]}"
    assert staged(run, repo, text) == (1, found("notes.md:2") + found("notes.md:4", EARLY))


def test_the_made_up_dates_pass_this_rule_under_tests_only(run: Run, repo: Path) -> None:
    for date in SHOWN:
        assert staged(run, repo, f"read {date}", "tests/test_x.py") == (0, "")
    assert staged(run, repo, f"read {OTHERS[0]}", "tests/test_x.py")[0] == 1
    assert staged(run, repo, f"read {SHOWN[0]}", "x/tests/x.py")[0] == 1


@pytest.mark.parametrize("end", ["allowed-date: cited", "<!-- allowed-date: a quotation -->"])
def test_a_marked_citation_passes(run: Run, repo: Path, end: str) -> None:
    assert staged(run, repo, f"Read {OTHERS[0]}, {OTHERS[7]} {end}") == (0, "")


@pytest.mark.parametrize(
    "line",
    [
        "allowed-date:",
        "allowed-date: ",
        "<!-- allowed-date: -->",
        "allowed-date cited",
        "allowed: cited",
        "disallowed-date: cited",
    ],
)
def test_a_marker_needs_its_name_and_a_reason(run: Run, repo: Path, line: str) -> None:
    assert staged(run, repo, f"Read {OTHERS[0]} {line}")[0] == 1


def test_a_marker_ends_the_dates_own_line(run: Run, repo: Path) -> None:
    marker = "allowed-date: cited"
    assert staged(run, repo, f"{marker} {OTHERS[0]}")[0] == 1  # the date is in the reason
    assert staged(run, repo, f"Read {OTHERS[0]}\n{marker}")[0] == 1
    assert staged(run, repo, f"{marker}\nRead {OTHERS[0]}")[0] == 1
    text = f"Read {OTHERS[0]} {marker}\nRead {OTHERS[0]}"
    assert staged(run, repo, text) == (1, found("notes.md:3", EARLY))


def test_a_marker_never_allows_a_date_near_a_birth_word(run: Run, repo: Path) -> None:
    text = f"born {OTHERS[0]} allowed-date: cited"
    assert staged(run, repo, text) == (1, found("notes.md:2"))


def listed(repo: Path, run: Run, *paths: str) -> None:
    text = f"[tool.birth-dates]\nnot-ours = {list(paths)}\n"
    (repo / "pyproject.toml").write_text(text, encoding="utf-8")
    assert run("git", "add", "pyproject.toml", cwd=repo).returncode == 0


def test_a_listed_file_passes_this_rule_and_only_it(run: Run, repo: Path) -> None:
    listed(repo, run, "a.lock")
    assert staged(run, repo, f"Read {OTHERS[0]}", "a.lock") == (0, "")
    assert staged(run, repo, f"born {OTHERS[0]}", "a.lock") == (1, found("a.lock:2"))
    assert staged(run, repo, f"Read {OTHERS[0]}", "a.lock") == (0, "")
    assert staged(run, repo, f"Read {OTHERS[0]}", "x/a.lock")[0] == 1  # the whole path


def test_the_list_is_read_as_staged(run: Run, repo: Path) -> None:
    listed(repo, run, "a.lock")
    (repo / "pyproject.toml").write_text("", encoding="utf-8")
    assert staged(run, repo, f"Read {OTHERS[0]}", "a.lock") == (0, "")
    assert run("git", "add", "pyproject.toml", cwd=repo).returncode == 0
    assert check(run, repo, "files")[0] == 1


def test_a_listed_files_path_is_still_read(run: Run, repo: Path) -> None:
    name = f"{OTHERS[9]}.lock"
    listed(repo, run, name)
    code, output = staged(run, repo, "nothing", name, hidden=OTHERS[9])
    assert (code, found("a path", EARLY) in output) == (1, True)


def test_no_path_is_marked(run: Run, repo: Path) -> None:
    name = f"{OTHERS[9]} allowed-date: cited"
    assert staged(run, repo, "nothing", name) == (1, found("a path", EARLY))


def test_a_message_is_checked_and_holds_no_marker(run: Run, repo: Path) -> None:
    message = repo / "message"
    for text in (f"Read {OTHERS[0]}\n", f"Read {OTHERS[0]} allowed-date: cited\n"):
        message.write_text(text, encoding="utf-8")
        assert check(run, repo, "message", message, hidden=OTHERS[0]) == (
            1,
            found("the commit message:1", EARLY),
        )


def test_a_pull_request_is_checked_and_holds_no_marker(
    pull: Callable[..., tuple[int, str]], run: Run, repo: Path
) -> None:
    text = f"Read {OTHERS[0]} allowed-date: cited"
    sha = commit(run, repo, text)
    assert pull(text, text) == (
        1,
        found(f"commit {sha[:12]}", EARLY) + found("title", EARLY) + found("description", EARLY),
    )


def test_the_list_names_only_lockfiles_and_licence_texts() -> None:
    settings = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    paths = settings["tool"]["birth-dates"]["not-ours"]
    assert paths == sorted(set(paths))
    for path in paths:
        assert (ROOT / path).is_file(), path
        lock = Path(path).name in {"uv.lock", "pnpm-lock.yaml"}
        licence = "OFL" in path or path.startswith(("site/public/fonts/", "LICENSES/"))
        assert lock or licence, path


# Every hook and the CI step run it

ROOT = CHECK.parents[1]


def test_the_hooks_run_it_at_commit_in_ci_and_on_the_message() -> None:
    config = (ROOT / ".pre-commit-config.yaml").read_text(encoding="utf-8")
    files = config[config.index("- id: birth-dates\n") :].split("- id: ", 2)[1]
    assert "check-birth-dates.py files" in files
    assert "always_run: true" in files
    assert "stages:" not in files  # the defaults: pre-commit, and manual, which CI runs
    assert "default_stages: [pre-commit, manual]" in config
    message = config[config.index("- id: birth-dates-message\n") :].split("- id: ", 2)[1]
    assert "check-birth-dates.py message" in message
    assert "stages: [commit-msg]" in message


def test_ci_checks_the_pull_requests_commits_and_text() -> None:
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    steps = ci.split("      - name: ")
    (step,) = [s for s in steps if "check-birth-dates.py pull-request" in s]
    for name in ("BASE_SHA:", "HEAD_SHA:", "PR_AUTHOR:", "PR_TITLE:", "PR_BODY:"):
        assert name in step, name
    policy = ci.index(".github/scripts/commit_policy.py")
    assert policy < ci.index("check-birth-dates.py pull-request")


# The two files are the same, byte for byte, wherever they are used: a change here is made there in
# the same step, with these lines.
SHARED = {
    "scripts/privacy_patterns.py": (
        "407dcef8bdf7260ac02c2f620a2ad157ce43eb53cb1d8c7395a55009dd252f94"
    ),
    "scripts/check-birth-dates.py": (
        "fba92c656773733680f6c153b27971d0789ccc9bdc1580c6bd7bd1d76a8f703b"
    ),
}


@pytest.mark.parametrize(("path", "sha256"), SHARED.items())
def test_a_shared_file_matches_its_recorded_sha256(path: str, sha256: str) -> None:
    assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == sha256
