"""scripts/check-built-site.py, run as CI runs it, on a clean built folder and on broken copies."""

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
