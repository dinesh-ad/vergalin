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
