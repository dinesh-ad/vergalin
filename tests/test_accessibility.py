"""site/scripts/accessibility.mjs, run on small made-up sites that each break one rule.

Every case starts from one page that passes every check, changes one thing, and expects the
finding that names the page and the rule; the unchanged page must pass. The checker drives the
Chrome that CHROME or google-chrome on PATH names, so these are marked "browser": CI's
Accessibility job runs them with pytest -m browser, and the default run leaves them out.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "site" / "scripts" / "accessibility.mjs"

pytestmark = pytest.mark.browser

SKIP = '<a href="#main" class="skip-link">Skip to content</a>'
PAGE = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>A made-up page</title>
    <link rel="stylesheet" href="/site.css">
  </head>
  <body>
    <a href="#main" class="skip-link">Skip to content</a>
    <header class="top"><a href="/">Home</a></header>
    <main id="main">
      <h1>A heading</h1>
      <p class="text">Some words to read, and <a href="/">a link</a>.</p>
      <ul><li>One thing in a list</li></ul>
    </main>
  </body>
</html>
"""

STYLE = """:root { color-scheme: light dark; }
body {
  margin: 0; font: 1rem/1.5 sans-serif;
  background: light-dark(#fff, #111); color: light-dark(#111, #eee);
}
a { color: light-dark(#0645ad, #9cf); }
.top { position: sticky; top: 0; z-index: 1; padding: 0.5rem; background: light-dark(#eee, #222); }
h1 { font-size: 2rem; }
.skip-link {
  position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0);
  white-space: nowrap;
}
.skip-link:focus {
  position: fixed; top: 0.5rem; left: 0.5rem; z-index: 2; width: auto; height: auto; clip: auto;
  padding: 0.5rem; background: light-dark(#fff, #111);
}
"""


def run(folder: Path, pages: dict[str, str], style: str = STYLE, *args: str) -> tuple[int, str]:
    for name, html in pages.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(html, encoding="utf-8")
    (folder / "site.css").write_text(style, encoding="utf-8")
    node = shutil.which("node")
    assert node is not None, "the browser tests need Node on PATH"
    done = subprocess.run(
        [node, str(CHECK), str(folder), *args],
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    return done.returncode, done.stdout + done.stderr


def page(old: str, new: str) -> str:
    assert old in PAGE
    return PAGE.replace(old, new)


def test_the_good_page_passes(tmp_path: Path) -> None:
    code, out = run(tmp_path, {"index.html": PAGE})
    assert code == 0, out
    assert "1 pages, " in out
    assert ", 0 findings, " in out


def test_it_prints_chromes_and_playwrights_versions(tmp_path: Path) -> None:
    _, out = run(tmp_path, {"index.html": PAGE})
    assert "Chrome " in out.splitlines()[0]
    assert ", playwright-core 1." in out.splitlines()[0]


def test_a_chrome_ahead_of_playwright_warns_and_goes_on(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ACCESSIBILITY_BUILT_FOR", "100.0")
    code, out = run(tmp_path, {"index.html": PAGE})
    assert code == 0, out
    warning = [line for line in out.splitlines() if line.startswith("::warning::Chrome ")]
    assert len(warning) == 1, out
    assert "is ahead of Chromium 100.0, which playwright-core 1." in warning[0]
    assert "move playwright-core to a release that supports this Chrome" in warning[0]


def test_a_chrome_that_does_not_start_fails_in_one_line_with_the_update_step(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CHROME", "/bin/false")
    code, out = run(tmp_path, {"index.html": PAGE})
    assert code == 1
    lines = [line for line in out.splitlines() if "did not launch" in line]
    assert len(lines) == 1, out
    assert "move playwright-core to a release that supports this Chrome" in lines[0]
    assert "at least 7 days old" in lines[0]


def test_an_image_without_alt_fails_axe(tmp_path: Path) -> None:
    (tmp_path / "dot.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8">'
        '<rect width="8" height="8"/></svg>'
    )
    code, out = run(tmp_path, {"index.html": page("<h1>", '<img src="/dot.svg"><h1>')})
    assert code == 1
    assert "/ [light, 1440 px]: axe image-alt: img: https://dequeuniversity.com/" in out


def test_every_page_is_checked_the_404_page_and_the_last_one_too(tmp_path: Path) -> None:
    bad = page("<h1>", '<img src="/nowhere.png"><h1>')
    code, out = run(tmp_path, {"index.html": PAGE, "404.html": bad, "zz/last.html": bad})
    assert code == 1
    assert "/404 [light, 1440 px]: axe image-alt" in out
    assert "/zz/last [light, 1440 px]: axe image-alt" in out
    assert "/ [light, 1440 px]: axe" not in out
    assert "3 pages, " in out


def test_a_colour_that_fails_only_in_dark_is_found_in_dark(tmp_path: Path) -> None:
    style = STYLE + ".text { color: light-dark(#111, #333); }\n"
    code, out = run(tmp_path, {"index.html": PAGE}, style)
    assert code == 1
    assert "/ [dark, 1440 px]: axe color-contrast" in out
    assert "/ [dark, 390 px]: axe color-contrast" in out
    assert "[light, 1440 px]: axe" not in out


def test_a_fault_shown_only_on_phones_is_found_at_the_phone_width(tmp_path: Path) -> None:
    style = STYLE + "@media (max-width: 767px) { .text { color: #bbb; background: #fff; } }\n"
    code, out = run(tmp_path, {"index.html": PAGE}, style)
    assert code == 1
    assert "/ [light, 390 px]: axe color-contrast" in out
    assert "1440 px]: axe" not in out


def test_a_page_wider_than_320_px_fails_reflow(tmp_path: Path) -> None:
    style = STYLE + ".text { width: 400px; }\n"
    code, out = run(tmp_path, {"index.html": PAGE}, style)
    assert code == 1
    assert "/ [light, 320 px reflow]: the page scrolls sideways (" in out
    assert "/ [dark, 320 px reflow]: the page scrolls sideways (" in out


def test_text_clipped_by_hidden_overflow_fails_reflow(tmp_path: Path) -> None:
    style = STYLE + ".text { width: 200px; overflow: hidden; white-space: nowrap; }\n"
    code, out = run(tmp_path, {"index.html": PAGE}, style)
    assert code == 1
    assert (
        '/ [light, 320 px reflow]: text clipped by hidden overflow: "a link"'
        " in main#main > p.text > a, by main#main > p.text"
    ) in out


def test_text_clipped_by_overflow_clip_fails_too(tmp_path: Path) -> None:
    style = STYLE + ".text { width: 200px; overflow: clip; white-space: nowrap; }\n"
    code, out = run(tmp_path, {"index.html": PAGE}, style)
    assert code == 1
    assert "/ [light, 320 px reflow]: text clipped by hidden overflow" in out


def test_a_layout_that_breaks_only_at_200_percent_fails(tmp_path: Path) -> None:
    # Wide only from 600 to 800 px: 1280 and 1440 at 200%, never 320, 390 or a desktop at 100%.
    style = STYLE + "@media (600px <= width <= 800px) { .text { width: 900px; } }\n"
    code, out = run(tmp_path, {"index.html": PAGE}, style)
    assert code == 1
    assert "/ [1280 px at 200%]: the page scrolls sideways (" in out
    assert "/ [1440 px at 200%]: the page scrolls sideways (" in out
    assert "320 px reflow" not in out


def test_text_sized_only_in_vw_never_doubles(tmp_path: Path) -> None:
    style = STYLE + ".text { font-size: 2vw; }\n"
    code, out = run(tmp_path, {"index.html": PAGE}, style)
    assert code == 1
    assert '/ [1440 px zoomed]: <p> "Some words to read, and a link." never reaches twice' in out
    assert '/ [390 px zoomed]: <p> "Some words to read, and a link." never reaches twice' in out


def test_text_that_grows_less_than_twice_by_500_percent_fails(tmp_path: Path) -> None:
    # 0.4rem + 2vw is 35.2 px at 1440 px and 60.8 px at 500%: 1.73 times, more than 1.5 but not 2.
    style = STYLE + ".text { font-size: calc(0.4rem + 2vw); }\n"
    code, out = run(tmp_path, {"index.html": PAGE}, style)
    assert code == 1
    assert '/ [1440 px zoomed]: <p> "Some words to read, and a link." never reaches twice' in out
    assert "[390 px zoomed]: <p>" not in out


def test_a_target_too_small_fails_the_wcag_2_2_rule(tmp_path: Path) -> None:
    style = (
        STYLE + ".tiny a { display: inline-block; width: 10px; height: 10px; overflow: hidden; }\n"
    )
    html = page("</ul>", '</ul>\n      <p class="tiny"><a href="/a">a</a><a href="/b">b</a></p>')
    code, out = run(tmp_path, {"index.html": html}, style)
    assert code == 1
    assert "/ [light, 1440 px]: axe target-size" in out


def test_text_that_doubles_only_at_500_percent_passes_and_says_so(tmp_path: Path) -> None:
    # 2.4rem at 1440 px; at 500% the viewport is 288 px, so 1rem x 5 = 5rem, at least twice 2.4rem.
    style = STYLE + ".text { font-size: clamp(1rem, 0.6rem + 2vw, 2.4rem); }\n"
    code, out = run(tmp_path, {"index.html": PAGE}, style)
    assert code == 0, out
    assert "/ [1440 px zoomed]: at 200% text is " in out


def test_a_page_without_a_skip_link_fails(tmp_path: Path) -> None:
    html = page(SKIP + "\n", "")
    code, out = run(tmp_path, {"index.html": html})
    assert code == 1
    assert (
        "/ [light, 1440 px keyboard]: the first Tab focuses a to /, not a skip link to #main"
        in out
    )
    assert (
        "/ [light, 390 px keyboard]: the first Tab focuses a to /, not a skip link to #main" in out
    )


def test_a_skip_link_after_another_link_fails(tmp_path: Path) -> None:
    html = page(
        SKIP + '\n    <header class="top"><a href="/">Home</a>',
        '<header class="top"><a href="/">Home</a>' + SKIP,
    )
    code, out = run(tmp_path, {"index.html": html})
    assert code == 1
    assert "the first Tab focuses a to /, not a skip link to #main" in out
    assert '/: the first focusable element is <a href="/">, not a skip link to #main' in out


def test_a_skip_link_shown_before_focus_fails(tmp_path: Path) -> None:
    style = STYLE.replace("clip: rect(0 0 0 0);", "").replace("width: 1px; height: 1px;", "")
    code, out = run(tmp_path, {"index.html": PAGE}, style)
    assert code == 1
    assert "/ [light, 1440 px keyboard]: the skip link shows before it has focus" in out


def test_a_focused_skip_link_off_screen_fails(tmp_path: Path) -> None:
    style = STYLE.replace("top: 0.5rem; left: 0.5rem;", "top: -10rem; left: 0.5rem;")
    code, out = run(tmp_path, {"index.html": PAGE}, style)
    assert code == 1
    assert "/ [light, 1440 px keyboard]: the focused skip link is not shown in the viewport" in out


def test_a_focused_skip_link_under_the_header_fails(tmp_path: Path) -> None:
    style = STYLE.replace("z-index: 2;", "z-index: 0;").replace("z-index: 1;", "z-index: 3;")
    code, out = run(tmp_path, {"index.html": PAGE}, style)
    assert code == 1
    assert (
        "/ [light, 1440 px keyboard]: the focused skip link is covered by another element" in out
    )


def test_a_main_without_its_id_fails(tmp_path: Path) -> None:
    code, out = run(tmp_path, {"index.html": page('<main id="main">', "<main>")})
    assert code == 1
    assert '/ [light, 1440 px keyboard]: the page needs exactly one <main id="main">' in out
    assert '/: the page needs exactly one <main id="main">' in out
    assert "/ [light, 1440 px keyboard]: after the skip link, Tab does not land in main" in out


def test_a_skip_link_whose_target_is_outside_main_fails(tmp_path: Path) -> None:
    html = page(
        '<main id="main">',
        '<div id="main"></div>\n    <nav class="top"><a href="/">Elsewhere</a></nav>\n    <main>',
    )
    code, out = run(tmp_path, {"index.html": html})
    assert code == 1
    assert "/ [light, 1440 px keyboard]: after the skip link, Tab does not land in main" in out


# A made-up tree of ids and the fields that give a person's kind: d1 and d2 have died, c1 is the
# creator, u1 is unnamed, x1 and x2 are former partners (x1 has no page, as one without consent),
# and l1 and l2 are living. In file order the first of each kind with a page is d1 (deceased), c1
# (creator), l1 (living), u1 (unnamed) and x2 (former partner); d2 and l2 are not opened.
TREE: dict[str, object] = {
    "version": 1,
    "families": [
        {
            "id": "f",
            "root": {
                "id": "d1",
                "partner": {"id": "d2"},
                "children": [
                    {"living": True, "id": "c1", "creator": True},
                    {
                        "living": True,
                        "id": "l1",
                        "partner": {"living": True, "id": "u1", "unnamed": True},
                    },
                    {
                        "living": True,
                        "id": "l2",
                        "partner": {"living": True, "id": "x1", "former": True},
                    },
                    {"living": True, "id": "x2", "former": True},
                ],
            },
        }
    ],
}
PEOPLE = ["d1", "d2", "c1", "l1", "u1", "l2", "x2"]
DARK_ONLY = '<p class="dark-only">Seen only in dark.</p>'
PHONE_ONLY = '<p class="phone-only">Seen only on phones.</p>'
FAULTS = STYLE + (
    ".dark-only { color: light-dark(#111, #333); }\n"
    "@media (max-width: 767px) { .phone-only { color: #bbb; background: #fff; } }\n"
)


def people_site(folder: Path, tree: dict[str, object], faults: dict[str, str]) -> dict[str, str]:
    """index.html and a page per person; a person in `faults` gets that markup in main."""
    (folder.parent / "tree.json").write_text(json.dumps(tree), encoding="utf-8")
    pages = {"index.html": PAGE}
    for person in PEOPLE:
        pages[f"people/{person}.html"] = page("</ul>", "</ul>\n      " + faults.get(person, ""))
    return pages


@pytest.fixture(scope="module")
def sampled(tmp_path_factory: pytest.TempPathFactory) -> tuple[int, str]:
    """One run of the made-up people with a fault on a sampled page (c1) and on another (l2)."""
    folder = tmp_path_factory.mktemp("people")
    site = folder / "dist"
    pages = people_site(site, TREE, {"c1": DARK_ONLY, "l2": DARK_ONLY + PHONE_ONLY})
    return run(site, pages, FAULTS, "--tree", str(folder / "tree.json"))


def test_the_full_set_runs_on_the_first_person_page_of_each_kind(sampled: tuple[int, str]) -> None:
    _, out = sampled
    assert (
        "person pages: every check on /people/c1 (creator), /people/u1 (unnamed),"
        " /people/x2 (former partner), /people/d1 (deceased), /people/l1 (living);"
        " the other 2, the same template, are not opened"
    ) in out


def test_a_sampled_person_page_keeps_every_check(sampled: tuple[int, str]) -> None:
    code, out = sampled
    assert code == 1
    assert "/people/c1 [dark, 1440 px]: axe color-contrast" in out


def test_the_other_person_pages_are_not_opened(sampled: tuple[int, str]) -> None:
    _, out = sampled
    assert "/people/l2 [" not in out


def test_a_kind_with_no_page_fails(tmp_path: Path) -> None:
    (tmp_path / "tree.json").write_text(json.dumps(TREE), encoding="utf-8")
    site = tmp_path / "dist"
    pages = {"index.html": PAGE, "people/c1.html": PAGE}
    code, out = run(site, pages, FAULTS, "--tree", str(tmp_path / "tree.json"))
    assert code == 1
    assert "/people: no person page of kind unnamed in the build" in out
    assert "/people: no person page of kind creator" not in out


def test_without_a_tree_every_person_page_gets_every_check(tmp_path: Path) -> None:
    pages = {"index.html": PAGE, "people/l2.html": page("</ul>", "</ul>\n      " + DARK_ONLY)}
    code, out = run(tmp_path, pages, FAULTS)
    assert code == 1
    assert "/people/l2 [dark, 1440 px]: axe color-contrast" in out
    assert "person pages:" not in out


FOCUS_FILL = "padding: 0.5rem; background: light-dark(#fff, #111);"


def test_a_focused_skip_link_that_fails_contrast_fails(tmp_path: Path) -> None:
    style = STYLE.replace(FOCUS_FILL, FOCUS_FILL + " color: light-dark(#bbb, #444);")
    code, out = run(tmp_path, {"index.html": PAGE}, style)
    assert code == 1
    for where in ("light, 1440", "light, 390", "dark, 1440", "dark, 390"):
        assert (
            f"/ [{where} px keyboard]: axe color-contrast on the focused skip link: https://"
            in out
        )


def test_a_focused_skip_link_that_fails_only_in_dark_is_found_in_dark(tmp_path: Path) -> None:
    style = STYLE.replace(FOCUS_FILL, FOCUS_FILL + " color: light-dark(#0645ad, #444);")
    code, out = run(tmp_path, {"index.html": PAGE}, style)
    assert code == 1
    assert "/ [dark, 1440 px keyboard]: axe color-contrast on the focused skip link" in out
    assert "[light, 1440 px keyboard]: axe color-contrast" not in out


def test_a_skip_link_is_measured_after_its_colours_stop_fading(tmp_path: Path) -> None:
    # At rest the link is pale on white; it fades for a second to the passing colours on focus.
    fade = (
        ".skip-link { color: #eee; background: #fff;"
        " transition: color 1s linear, background-color 1s linear; }\n"
        ".skip-link:focus { color: light-dark(#0645ad, #9cf); }\n"
    )
    code, out = run(tmp_path, {"index.html": PAGE}, STYLE + fade)
    assert code == 0, out


def test_a_skip_link_whose_colours_never_settle_fails(tmp_path: Path) -> None:
    pulse = (
        "@keyframes pulse { from { color: #0645ad; } to { color: #003366; } }\n"
        ".skip-link:focus { animation: pulse 0.5s infinite alternate; }\n"
    )
    code, out = run(tmp_path, {"index.html": PAGE}, STYLE + pulse)
    assert code == 1
    assert "/ [light, 1440 px keyboard]: the focused skip link's colours never settle" in out


def test_every_page_is_read_for_its_skip_link_and_main_without_a_browser(tmp_path: Path) -> None:
    """Same language and layout as the home page: only its HTML is read for the keyboard rules."""
    pages = {
        "index.html": PAGE,
        "other.html": page('<main id="main">', "<main>"),
        "zz.html": page(SKIP + "\n", '<a href="/elsewhere">First</a>\n    ' + SKIP + "\n"),
    }
    code, out = run(tmp_path, pages)
    assert code == 1
    assert '/other: the page needs exactly one <main id="main">' in out
    assert "/other [light, 1440 px keyboard]" not in out
    assert (
        '/zz: the first focusable element is <a href="/elsewhere">, not a skip link to #main'
        in out
    )
    assert "skip link: the keyboard check on / (en)" in out


def test_the_keyboard_check_runs_once_per_language(tmp_path: Path) -> None:
    tamil = PAGE.replace('<html lang="en">', '<html lang="ta">')
    style = STYLE + "html:lang(ta) .skip-link:focus { color: #bbb; }\n"
    code, out = run(
        tmp_path, {"index.html": PAGE, "ta.html": tamil, "ta/other.html": tamil}, style
    )
    assert code == 1
    assert "skip link: the keyboard check on / (en), /ta (ta);" in out
    assert "/ta [light, 1440 px keyboard]: axe color-contrast on the focused skip link" in out
    assert "/ta/other [light, 1440 px keyboard]" not in out


def test_the_keyboard_check_runs_once_per_layout(tmp_path: Path) -> None:
    # A second layout: the skip link just before main, no header; its focused link sits off screen.
    signin = page('\n    <header class="top"><a href="/">Home</a></header>', "")
    style = STYLE + ".skip-link:focus:has(+ main) { top: -10rem; }\n"
    code, out = run(tmp_path, {"index.html": PAGE, "sign-in.html": signin}, style)
    assert code == 1
    assert "skip link: the keyboard check on / (en), /sign-in (en);" in out
    assert (
        "/sign-in [light, 1440 px keyboard]: the focused skip link is not shown in the viewport"
        in out
    )
    assert "/ [light, 1440 px keyboard]: the focused skip link is not shown" not in out
