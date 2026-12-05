"""scripts/check-built-site.py, run as CI runs it, on a clean built folder and on broken copies."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

CHECK = Path(__file__).resolve().parents[1] / "scripts" / "check-built-site.py"
PAGE = (
    '<!doctype html><html lang="{lang}"><head><link rel="stylesheet" href="/a.css"></head>'
    "<body>{body}</body></html>"
)


def built(throwaway: Path, body: str = "<p>Hello</p>", lang: str = "en") -> Path:
    folder = throwaway / "dist"
    (folder / "ta").mkdir(parents=True)
    (folder / "index.html").write_text(PAGE.format(lang=lang, body=body))
    (folder / "ta.html").write_text(PAGE.format(lang="ta", body="<p>வணக்கம்</p>"))
    (folder / "logo.svg").write_text("<svg/>")
    return folder


def check(folder: Path) -> tuple[int, str]:
    result = subprocess.run(
        [sys.executable, "-B", str(CHECK), str(folder)],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    return result.returncode, result.stdout + result.stderr


def test_a_clean_build_passes(throwaway: Path) -> None:
    assert check(built(throwaway))[0] == 0


@pytest.mark.parametrize(
    ("body", "reported"),
    [
        ("<script>1</script>", "a <script> element"),
        ('<script src="/a.js"></script>', "a <script> element"),
        ("<style>p{}</style>", "a <style> element"),
        ('<p style="color:red">x</p>', "a style attribute on <p>"),
        ('<a href="/" onclick="x()">x</a>', "onclick on <a>"),
        ('<img src="/a.png">', "an <img> without alt"),
    ],
)
def test_what_the_policy_refuses_fails(throwaway: Path, body: str, reported: str) -> None:
    code, output = check(built(throwaway, body=body))
    assert (code, reported in output) == (1, True)


def test_a_script_file_fails(throwaway: Path) -> None:
    folder = built(throwaway)
    (folder / "_astro").mkdir()
    (folder / "_astro" / "client.js").write_text("")
    code, output = check(folder)
    assert (code, "_astro/client.js: a script file" in output) == (1, True)


@pytest.mark.parametrize("lang", ["", "fr"])
def test_a_page_without_its_language_fails(throwaway: Path, lang: str) -> None:
    code, output = check(built(throwaway, lang=lang))
    assert (code, "<html lang>" in output) == (1, True)


def test_three_glass_elements_pass(throwaway: Path) -> None:
    body = '<header class="glass a"></header><div class="b glass"></div><p class="glass">x</p>'
    assert check(built(throwaway, body=body))[0] == 0


def test_a_fourth_glass_element_fails(throwaway: Path) -> None:
    body = '<header class="glass"></header>' + '<p class="x glass">x</p>' * 3
    code, output = check(built(throwaway, body=body))
    assert (code, "4 glass elements, more than 3" in output) == (1, True)


def test_a_class_that_only_contains_the_word_is_not_glass(throwaway: Path) -> None:
    body = '<p class="glass"></p>' * 3 + '<a class="btn-glass glassy">x</a>'
    assert check(built(throwaway, body=body))[0] == 0


SIGN_OUT = '<form method="post" action="/auth/logout"><button>Sign out</button></form>'


@pytest.mark.parametrize("form", ['<form action="/x"><button>x</button></form>', SIGN_OUT])
def test_a_form_on_any_other_page_fails(throwaway: Path, form: str) -> None:
    code, output = check(built(throwaway, body=form))
    assert (code, "index.html: line 1: a <form> element" in output) == (1, True)


def test_the_sign_out_page_may_post_to_the_sign_out_address(throwaway: Path) -> None:
    folder = built(throwaway)
    (folder / "auth").mkdir()
    (folder / "auth" / "sign-out.html").write_text(PAGE.format(lang="en", body=SIGN_OUT))
    assert check(folder)[0] == 0


@pytest.mark.parametrize(
    "form",
    [
        SIGN_OUT.replace("post", "get"),
        SIGN_OUT.replace(' method="post"', ""),
        SIGN_OUT.replace("/auth/logout", "/other"),
        SIGN_OUT * 2,
    ],
)
def test_any_other_form_on_the_sign_out_page_fails(throwaway: Path, form: str) -> None:
    folder = built(throwaway)
    (folder / "auth").mkdir()
    (folder / "auth" / "sign-out.html").write_text(PAGE.format(lang="en", body=form))
    code, output = check(folder)
    assert (code, "auth/sign-out.html: line 1: a <form> element" in output) == (1, True)


THEME = (
    '<form method="post" action="/prefs/theme"><input type="hidden" name="back" value="/">'
    '<button name="scheme" value="dark">Dark</button></form>'
)


def family_build(throwaway: Path, body: str) -> Path:
    """A family build: it has the sign-out page, and its home page holds the given body."""
    folder = built(throwaway, body=body)
    (folder / "auth").mkdir()
    (folder / "auth" / "sign-out.html").write_text(PAGE.format(lang="en", body=SIGN_OUT + THEME))
    return folder


@pytest.mark.parametrize("body", [THEME, THEME * 2])
def test_a_family_page_may_hold_the_scheme_switch_in_its_header_and_footer(
    throwaway: Path, body: str
) -> None:
    code, output = check(family_build(throwaway, body))
    assert code == 0, output


@pytest.mark.parametrize(
    "body",
    [
        THEME * 3,
        THEME.replace("post", "get"),
        THEME.replace(' method="post"', ""),
        THEME.replace("/prefs/theme", "/prefs/other"),
    ],
)
def test_any_other_scheme_form_on_a_family_page_fails(throwaway: Path, body: str) -> None:
    code, output = check(family_build(throwaway, body))
    assert (code, "index.html: line 1: a <form> element" in output) == (1, True)


def test_a_public_build_holds_no_scheme_switch(throwaway: Path) -> None:
    code, output = check(built(throwaway, body=THEME))
    assert (code, "index.html: line 1: a <form> element" in output) == (1, True)


# Years only: no full date on a page but the privacy pages' own date


DATES = ["12 March 1990", "1990-03-12", "12/03/1990", "7 \u0bae\u0bc7 1985", f"{1985} April 7"]
EFFECTIVE = '<p>Effective <time datetime="2026-11-27">27 November 2026</time></p>'


@pytest.mark.parametrize("date", DATES)
def test_a_full_date_on_a_page_fails_and_is_not_shown(throwaway: Path, date: str) -> None:
    for body in (
        f"<p>Example {date}</p>",
        f'<p title="{date}">x</p>',
        f"<p>a<b>{date}</b></p>",
        f"<p>Example {date.replace(' ', '&nbsp;')}</p>",
    ):
        code, output = check(built(throwaway, body=body))
        assert code == 1, body
        assert "index.html: line 1: a full date in " in output
        assert date not in output
        shutil.rmtree(throwaway / "dist")


def test_a_date_inside_time_passes_on_the_privacy_page_only(throwaway: Path) -> None:
    folder = built(throwaway)
    (folder / "privacy.html").write_text(PAGE.format(lang="en", body=EFFECTIVE))
    assert check(folder) == (0, check(folder)[1])
    (folder / "ta").mkdir(exist_ok=True)
    (folder / "ta" / "privacy.html").write_text(PAGE.format(lang="en", body=EFFECTIVE))
    assert check(folder)[0] == 1, "the old Tamil privacy page is gone, and with it its date"
    (folder / "ta" / "privacy.html").unlink()
    (folder / "family-tree.html").write_text(PAGE.format(lang="en", body=EFFECTIVE))
    code, output = check(folder)
    found = [line.split(": ", 1)[1] for line in output.splitlines()]
    assert (code, found) == (
        1,
        ["line 1: a full date in datetime", "line 1: a full date in the text"],
    )


def test_a_date_outside_time_fails_on_a_privacy_page_too(throwaway: Path) -> None:
    folder = built(throwaway)
    (folder / "privacy.html").write_text(
        PAGE.format(lang="en", body=f"{EFFECTIVE}<p>and 12 March 1990</p>")
    )
    assert check(folder)[0] == 1
    (folder / "privacy.html").write_text(
        PAGE.format(lang="en", body=f'{EFFECTIVE}<p title="1990-03-12">x</p>')
    )
    assert check(folder)[0] == 1


def test_numbers_that_draw_and_name_files_are_not_dates(throwaway: Path) -> None:
    body = '<svg viewBox="0 0 12 3"><path d="M1990-03-12 1.2.90"/></svg>'
    body += '<img src="/a-12.3.90.png" alt="">'
    assert check(built(throwaway, body=body))[0] == 0
    assert check(built_again(throwaway, "<p>About 1910 to 1980, turns 66 this year</p>"))[0] == 0


def built_again(throwaway: Path, body: str) -> Path:
    shutil.rmtree(throwaway / "dist")
    return built(throwaway, body=body)
