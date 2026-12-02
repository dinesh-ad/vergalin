"""Family mode from each relative's own place (the decision record of 2026-12-02 on viewers).

One build holds every viewpoint: an element marked data-for-viewer="<id>" is hidden and for
that relative only; the creator's version, data-for-viewer="", is shown until the host that
serves the build picks; data-not-for-viewer="<id>" is for everyone but that relative. serve()
below does what that host does. Who everyone is to each other is checked against
tests/fixtures/tree/viewers-kinship.txt, written by hand from the drawn tree. These build the
site, so they are marked "build", like tests/test_build_settings.py.
"""

import json
import os
import re
import shutil
import subprocess
import tempfile
from collections.abc import Iterator
from html import unescape
from itertools import pairwise
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "tree"
TABLE = FIXTURES / "viewers-kinship.txt"
CREATOR_VIEW = FIXTURES / "creator-view.json"
CREATOR = "a09"
DECEASED = ["a01", "a02"]
NAMES = ("viewers", "family-mode")
TWICE = "viewers-twice"  # three couples join three families in a ring: pairs joined in two ways
VOID = {"img", "br", "hr", "input", "link", "meta", "path", "source"}
MARK = re.compile(r'<(\w+)\b[^>]*?\sdata-for-viewer(?:="([a-z0-9]*)")?(?=[\s>])[^>]*>')
ROLES = re.compile(r"\b(?:husband|wife|son|daughter|keeper)s?\b|grandson|granddaughter", re.I)

NOT_FOR = re.compile(r'<span data-not-for-viewer="([a-z0-9]+)">([^<]*)</span>')

pytestmark = pytest.mark.build


def build(out: Path, name: str) -> None:
    corepack = shutil.which("corepack")
    assert corepack is not None, "the build tests need Node's corepack on PATH"
    env = os.environ | {"ASTRO_TELEMETRY_DISABLED": "1", "SITE_MODE": "family"}
    env["TREE_DATA"] = str(FIXTURES / f"{name}.json")
    done = subprocess.run(
        [corepack, "pnpm", "exec", "astro", "build", "--outDir", str(out)],
        cwd=ROOT / "site",
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr


@pytest.fixture(scope="module")
def sites() -> Iterator[dict[str, Path]]:
    """Both made-up trees, each built once in family mode."""
    folder = Path(tempfile.mkdtemp(prefix="test-viewers-", dir=ROOT / "site" / ".astro"))
    try:
        for name in NAMES:
            build(folder / name, name)
        yield {name: folder / name for name in NAMES}
    finally:
        shutil.rmtree(folder)


@pytest.fixture(scope="module")
def twice() -> Iterator[Path]:
    folder = Path(tempfile.mkdtemp(prefix="test-viewers-", dir=ROOT / "site" / ".astro"))
    try:
        build(folder / TWICE, TWICE)
        yield folder / TWICE
    finally:
        shutil.rmtree(folder)


@pytest.fixture(scope="module")
def family(sites: dict[str, Path]) -> Path:
    return sites["viewers"]


def pages(out: Path) -> dict[str, str]:
    return {str(p.relative_to(out)): p.read_text(encoding="utf-8") for p in out.rglob("*.html")}


def text(html: str) -> str:
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", html))).strip()


def marked(html: str) -> list[tuple[str, int, int]]:
    """Every marked element: the viewer ("" for the creator's version), its start and its end."""
    found = []
    for mark in MARK.finditer(html):
        tag, depth, end = mark.group(1), 0, None
        assert tag not in VOID
        for m in re.finditer(rf"<(/?){tag}\b[^>]*>", html[mark.start() :]):
            depth += -1 if m.group(1) else 1
            if depth == 0:
                end = mark.start() + m.end()
                break
        assert end is not None, html[mark.start() : mark.start() + 120]
        found.append((mark.group(2) or "", mark.start(), end))
    return found


def serve(html: str, viewer: str) -> str:
    """The page as the host serves it: a viewer keeps only their own elements, shown; someone not
    linked ("") keeps only the creator's version; everyone keeps what is not for another. Every
    mark goes."""
    html = NOT_FOR.sub(
        lambda m: "" if m.group(1) == viewer else f"<span>{m.group(2)}</span>", html
    )
    out, at = [], 0
    for who, start, end in marked(html):
        out.append(html[at:start])
        if who == viewer:
            tag = html[start : html.index(">", start) + 1]
            plain = re.sub(r'\sdata-for-viewer(?:="[a-z0-9]*")?|\shidden(?=[\s>])', "", tag)
            out.append(plain + html[start + len(tag) : end])
        at = end
    return "".join(out) + html[at:]


def table() -> dict[str, dict[str, str]]:
    """The hand-written table: viewer, then person, then what they are to the viewer."""
    found: dict[str, dict[str, str]] = {}
    viewer = ""
    for line in TABLE.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            continue
        if line.startswith("["):
            viewer = line[1:-1]
            found[viewer] = {}
            continue
        words, ids = line.split(": ")
        for person in ids.split():
            assert person not in found[viewer], (viewer, person)
            found[viewer][person] = words
    return found


def relation(html: str) -> str | None:
    line = re.search(r'<p data-slot="relation"[^>]*>([^<]*)</p>', html)
    return unescape(line.group(1)) if line else None


# Who everyone is to each other


def test_every_pair_reads_as_the_hand_written_table_says(family: Path) -> None:
    html = {p.stem: p.read_text(encoding="utf-8") for p in (family / "people").glob("*.html")}
    want = table()
    assert len(html) >= 40
    assert set(want) == set(html) - set(DECEASED)
    wrong = []
    for viewer, people in want.items():
        for person in html:
            expected = "This is you" if person == viewer else None
            if person in people:
                words = people[person]
                expected = words if words.startswith("Family by ") else f"Your {words}"
            got = relation(serve(html[person], viewer))
            if got != expected:
                wrong.append(f"{person} to {viewer}: {got!r}, not {expected!r}")
    assert wrong == []


# Each relation's inverses, by generations: what the other side may be called.
INVERSE = {
    "partner": "partner",
    "father|mother|parent": "child",
    "grandfather|grandmother|grandparent": "grandchild",
    "great-grandfather|great-grandmother": "great-grandchild",
    "brother|sister|sibling": "brother|sister|sibling",
    "uncle|aunt|parent's sibling": "nephew|niece|sibling's child",
    "great-uncle|great-aunt|grandparent's sibling": "grandnephew|grandniece|sibling's grandchild",
}


def inverse_of(words: str, other: str) -> bool:
    """Whether two blood words can be each other's inverse; True where neither is in the list."""
    for up, down in INVERSE.items():
        ups, downs = up.split("|"), down.split("|")
        if words in ups:
            return other in downs
        if words in downs:
            return other in ups
    return words == other if "cousin" in words else True


def test_each_relation_has_its_inverse(family: Path) -> None:
    """Both ways from the pages: blood words invert, with as many partner links each way. A neutral
    word ("sibling's child") is a step longer than its inverse, so one side may read by family
    alone; the rule holds for the lines that remain."""
    html = {p.stem: p.read_text(encoding="utf-8") for p in (family / "people").glob("*.html")}
    living = sorted(set(html) - set(DECEASED))
    said = {(v, p): relation(serve(html[p], v)) for v in living for p in living}
    for (viewer, person), words in said.items():
        back = said[person, viewer]
        assert words is not None, (viewer, person)
        assert back is not None, (viewer, person)
        if viewer == person:
            continue
        one, two = words.removeprefix("Your "), back.removeprefix("Your ")
        if one.startswith("Family by ") or two.startswith("Family by "):
            continue
        assert one.count("partner") == two.count("partner"), (viewer, person, one, two)
        if "partner" not in one or one == "partner":
            assert inverse_of(one, two), (viewer, person, one, two)


FAMILIES = {
    "a": "Example Oak's family",
    "b": "Example Maple's family",
    "c": "Example Rowan's family",
}
# Two were born into one family and joined another: both are theirs.
OWN_FAMILIES = {
    "b03": {FAMILIES["a"], FAMILIES["b"]},
    "c04": {FAMILIES["b"], FAMILIES["c"]},
}


def test_a_line_has_at_most_two_partner_links_and_three_possessive_steps(family: Path) -> None:
    by_family = 0
    for page in (family / "people").glob("*.html"):
        for viewer in table():
            words = relation(serve(page.read_text(encoding="utf-8"), viewer))
            assert words is not None, (viewer, page.stem)
            if words.startswith("Family by partnership, "):
                # The viewer's own families are never named to them.
                named = words.removeprefix("Family by partnership, through ")
                assert named not in OWN_FAMILIES.get(viewer, {FAMILIES[viewer[0]]}), (
                    viewer,
                    words,
                )
                by_family += 1
                continue
            steps = words.removeprefix("Your ").split("'s ")
            assert steps.count("partner") <= 2, (viewer, page.stem, words)
            assert len(steps) <= 3, (viewer, page.stem, words)
    assert by_family > 100


@pytest.mark.parametrize(
    ("viewer", "person", "words"),
    [
        # Not "Your partner's sister's partner": the fewest partner links win.
        ("f02", "h03", "Your brother's partner's brother"),
        ("h03", "f02", "Your sister's partner's sister"),
        ("g02", "h02", "Your sister's partner's sister"),
        ("h02", "g02", "Your brother's partner's brother"),
        ("f03", "g03", "Your sister's partner's sister"),
        ("g03", "f03", "Your brother's partner's brother"),
    ],
)
def test_of_two_ways_the_one_with_the_fewest_partner_links_is_said(
    twice: Path, viewer: str, person: str, words: str
) -> None:
    html = (twice / "people" / f"{person}.html").read_text(encoding="utf-8")
    assert relation(serve(html, viewer)) == words


def test_no_viewpoint_holds_a_role_word_or_in_law(sites: dict[str, Path]) -> None:
    for out in sites.values():
        for name, html in pages(out).items():
            assert ROLES.findall(html) == [], name
            assert "-in-law" not in html, name


# The creator's version, for someone not linked


def test_the_creators_lines_and_links_are_mains_byte_for_byte(sites: dict[str, Path]) -> None:
    """creator-view.json holds every such line and link of main's build before viewers. Not whole
    pages: the years say "turns N this year", which changes each January."""
    want = json.loads(CREATOR_VIEW.read_text(encoding="utf-8"))
    for name, out in sites.items():
        got: dict[str, list[str]] = {}
        for page, html in pages(out).items():
            found = [html[s:e] for who, s, e in marked(html) if who == ""]
            if found:
                got[page] = [re.sub(r' data-for-viewer(?:="")?', "", f, count=1) for f in found]
        assert got == want[name], name


# The marks


def test_every_viewers_element_is_hidden_and_the_creators_version_is_not(
    sites: dict[str, Path],
) -> None:
    for out in sites.values():
        seen = set()
        for name, html in pages(out).items():
            for who, start, _ in marked(html):
                tag = html[start : html.index(">", start) + 1]
                assert bool(re.search(r"\shidden(?=[\s>])", tag)) == (who != ""), (name, tag)
                seen.add(who)
        assert len(seen) > 20


def test_words_not_for_a_viewer_are_shown_and_have_their_own_version(family: Path) -> None:
    """Each is on that person's own page, visible, and followed by the version that is for them."""
    found = 0
    for name, html in pages(family).items():
        for m in NOT_FOR.finditer(html):
            found += 1
            assert name == f"people/{m.group(1)}.html"
            assert html[m.end() :].startswith(f'<span data-for-viewer="{m.group(1)}" hidden>'), (
                name
            )
        assert html.count("data-not-for-viewer") == len(NOT_FOR.findall(html)), name
    assert found > 40


def test_no_marked_element_is_inside_another(sites: dict[str, Path]) -> None:
    for out in sites.values():
        for name, html in pages(out).items():
            spans = [(start, end) for _, start, end in marked(html)]
            for (_, end), (start, _) in pairwise(spans):
                assert end <= start, name


def test_only_the_living_are_viewers(family: Path) -> None:
    living = set(table())
    for name, html in pages(family).items():
        assert {who for who, _, _ in marked(html)} <= living | {""}, name
    assert marked((family / "people" / "a01.html").read_text(encoding="utf-8"))


def test_pages_outside_the_tree_hold_no_mark(sites: dict[str, Path]) -> None:
    """The sign-in pages are served to anyone; the privacy pages and the 404 are about no one."""
    for out in sites.values():
        html = pages(out)
        plain = [n for n in html if n.startswith("auth/") or "privacy" in n or n == "404.html"]
        assert len(plain) == 8
        for name in plain:
            assert "data-for-viewer" not in html[name], name


# The places


def chip_cards(html: str) -> list[str]:
    return re.findall(r'data-slot="you"[^>]*>([^<]*)<', html)


@pytest.mark.parametrize("viewer", [CREATOR, "a13", "a10", "a08", "c05"])
def test_the_viewer_is_marked_you_on_their_own_cards_only(family: Path, viewer: str) -> None:
    for name in ("family-tree.html", "family-tree/all.html", "people.html"):
        html = serve((family / name).read_text(encoding="utf-8"), viewer)
        if name == "people.html":
            # By family, and A to Z for someone named.
            assert len(chip_cards(html)) == (1 if viewer == "a08" else 2), name
            continue
        cards = re.findall(rf'data-person="{viewer}"', html)
        assert len(chip_cards(html)) == len(cards), name
        assert set(chip_cards(html)) <= {"You"}, name
    own = (family / "people" / f"{viewer}.html").read_text(encoding="utf-8")
    assert "You" in chip_cards(serve(own, viewer))
    assert chip_cards(serve(own, "")) == []


@pytest.mark.parametrize("viewer", [CREATOR, "a13", "a10", "a08", "c05"])
def test_the_ways_on_lead_to_the_viewer(family: Path, viewer: str) -> None:
    link = rf'<a href="/people/{viewer}"[^>]*>%s you</a>'
    for name in ("family-tree.html", "family-tree/all.html"):
        html = serve((family / name).read_text(encoding="utf-8"), viewer)
        assert len(re.findall(link % "Start from", html)) == 1, name
        assert "Start from Example" not in html, name
    html = serve((family / "people.html").read_text(encoding="utf-8"), viewer)
    assert len(re.findall(link % "Back to", html)) == 1
    assert "Back to Example Linden" not in html
    for page in (family / "people").glob("*.html"):
        html = serve(page.read_text(encoding="utf-8"), viewer)
        assert len(re.findall(link % "Back to", html)) == (page.stem != viewer), page.stem
        assert "Back to Example" not in html, page.stem


@pytest.mark.parametrize(
    ("viewer", "line"),
    [
        (CREATOR, "Welcome. You are in Example Oak's family, generation 3."),
        ("a13", "Welcome. You are in Example Oak's family, generation 3."),
        ("a10", "Welcome. You joined Example Oak's family, generation 3."),
        ("b03", "Welcome. You are in Example Maple's family, generation 2."),  # joined Oak's too
        ("c04", "Welcome. You are in Example Rowan's family, generation 2."),  # joined Maple's too
    ],
)
def test_the_tree_and_home_pages_welcome_the_viewer(family: Path, viewer: str, line: str) -> None:
    for name in ("family-tree.html", "family-tree/all.html", "index.html", "ta.html"):
        html = (family / name).read_text(encoding="utf-8")
        served = serve(html, viewer)
        welcome = re.search(r'<p [^>]*data-slot="welcome"[^>]*>(.*?)</p>', served, re.S)
        assert welcome, name
        assert text(welcome.group(1)).startswith(line), name
        assert f'href="/people/{viewer}"' in welcome.group(1), name
        assert "min-h-11" in welcome.group(1), name  # 44 px on phones
        if name == "ta.html":
            assert 'lang="en"' in welcome.group(0)
        assert 'data-slot="welcome"' not in serve(html, ""), name
        if name in ("index.html", "ta.html"):
            # In the hero, whose sky starts under the header and would cover a line above it.
            assert served.index('class="hero"') < served.index('data-slot="welcome"'), name
            assert served.index('data-slot="welcome"') < served.index('id="hero"'), name


# The viewer's own page speaks to them


def headings(html: str) -> str:
    """The section headings and the terms of "In numbers", in order."""
    return " | ".join(text(h) for h in re.findall(r"<(?:h2|dt)\b.*?</(?:h2|dt)>", html, re.S))


def test_the_viewers_own_page_speaks_to_them_and_others_pages_do_not(family: Path) -> None:
    html = (family / "people" / "a13.html").read_text(encoding="utf-8")
    theirs = (
        "Parents | With their partner | Their children \N{MIDDLE DOT} 2 known"
        " | Brothers and sisters \N{MIDDLE DOT} 1 known | In numbers"
        " | Known children | Grandchildren | Known brothers and sisters"
    )
    yours = (
        "Parents | With your partner | Your children \N{MIDDLE DOT} 2 known"
        " | Your brothers and sisters \N{MIDDLE DOT} 1 known | In numbers"
        " | Your known children | Your grandchildren | Your known brothers and sisters"
    )
    assert headings(serve(html, "a13")) == yours
    for viewer in ("", CREATOR, "a14"):
        assert headings(serve(html, viewer)) == theirs, viewer
    for page in (family / "people").glob("*.html"):
        served = headings(serve(page.read_text(encoding="utf-8"), "a13"))
        assert ("your " in served.lower()) == (page.stem == "a13"), page.stem


# The size: bytes of viewers' elements for each viewer, so the cap holds as the family grows

CAPS = {
    "people/": 600,
    "people.html": 1200,
    "family-tree": 1200,
    "index.html": 400,
    "ta.html": 400,
}


def test_each_viewers_elements_stay_small(family: Path) -> None:
    viewers = len(table())
    for name, html in pages(family).items():
        cap = next((c for prefix, c in CAPS.items() if name.startswith(prefix)), 0)
        size = sum(len(html[s:e].encode()) for who, s, e in marked(html) if who != "")
        assert size / viewers <= cap, f"{name}: {size / viewers:.0f} bytes a viewer, over {cap}"


# The stylesheets


def test_every_class_on_a_marked_element_is_in_its_pages_stylesheets(family: Path) -> None:
    for name, html in pages(family).items():
        sheets = re.findall(r'<link rel="stylesheet" href="/(_astro/[^"]+\.css)"', html)
        css = "".join((family / sheet).read_text(encoding="utf-8") for sheet in sheets)
        names = re.findall(r"\.((?:\\.|[A-Za-z0-9_-])+)", css)
        defined = {re.sub(r"\\(.)", r"\1", n) for n in names}
        for _, start, end in marked(html):
            for value in re.findall(r'class="([^"]*)"', html[start:end]):
                assert set(unescape(value).split()) <= defined, (name, value)


def test_the_home_page_still_loads_only_the_sites_own_stylesheet(family: Path) -> None:
    for name in ("index.html", "ta.html"):
        html = (family / name).read_text(encoding="utf-8")
        assert len(re.findall(r'<link rel="stylesheet"', html)) == 1, name
