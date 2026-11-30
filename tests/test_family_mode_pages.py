"""Family mode's tree, person pages and Everyone page, built from the made-up family in
tests/fixtures/tree/family-mode.json (the decision record of 2026-11-30 in docs/decisions/).

The tree page follows the creator's line through every family; every other member with children
gets a closed branch, nested at most three deep, after which a link leads to that person's page.
Every person has a page by id, and the Everyone page lists them all. Public mode builds none of it.
The tests read the built HTML and CSS; `data-person` marks each person's card, `data-branch` each
branch. They build the site, so they are marked "build", like tests/test_build_settings.py.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from html import unescape
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "tree" / "family-mode.json"
CHECK = ROOT / "scripts" / "check-built-site.py"
CREATOR = "p08"
NEVER = ["Example Secret"]  # a former partner without consent

pytestmark = pytest.mark.build

type Entry = dict[str, Any]


def build(out: Path, mode: str) -> None:
    corepack = shutil.which("corepack")
    assert corepack is not None, "the build tests need Node's corepack on PATH"
    env = os.environ | {"ASTRO_TELEMETRY_DISABLED": "1", "TREE_DATA": str(FIXTURE)}
    env["SITE_MODE"] = mode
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


def built(mode: str) -> Iterator[Path]:
    folder = Path(
        tempfile.mkdtemp(prefix=f"test-family-pages-{mode}-", dir=ROOT / "site" / ".astro")
    )
    try:
        build(folder / "dist", mode)
        yield folder / "dist"
    finally:
        shutil.rmtree(folder)


@pytest.fixture(scope="module")
def family() -> Iterator[Path]:
    yield from built("family")


@pytest.fixture(scope="module")
def public() -> Iterator[Path]:
    yield from built("public")


def page(out: Path, name: str) -> str:
    return (out / name).read_text(encoding="utf-8")


def text(html: str) -> str:
    """The page's visible words: tags removed, entities decoded, spaces collapsed."""
    body = re.sub(r"<(script|style)\b.*?</\1>", " ", html, flags=re.S)
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", body))).strip()


def element(html: str, attribute: str, value: str) -> str:
    """The outer HTML of the first element whose attribute has the value, by tag balance."""
    match = re.search(rf'<(\w+)\b[^>]*\b{attribute}="{re.escape(value)}"', html)
    assert match is not None, f'no element with {attribute}="{value}"'
    tag, start = match.group(1), match.start()
    depth = 0
    for m in re.finditer(rf"<(/?){tag}\b[^>]*?(/?)>", html[start:]):
        if m.group(2):
            continue
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return html[start : start + m.end()]
    raise AssertionError(f"unbalanced <{tag}>")


def cards(html: str, person: str) -> list[str]:
    """Every card of the person: each element marked with their data-person, from its tag."""
    starts = [html.rfind("<", 0, m.start()) for m in re.finditer(rf'data-person="{person}"', html)]
    return [element(html[start:], "data-person", person) for start in starts]


def tree() -> list[Entry]:
    families: list[Entry] = json.loads(FIXTURE.read_text(encoding="utf-8"))["families"]
    return families


def everyone() -> dict[str, Entry]:
    """Every person in the fixture by id, left out: a former partner without consent."""
    found: dict[str, Entry] = {}

    def walk(entry: Entry) -> None:
        found.setdefault(entry["id"], entry)
        partner = entry.get("partner")
        if partner and not (partner.get("former") and not partner.get("consent")):
            walk(partner)
        for child in entry.get("children", []):
            walk(child)

    for family in tree():
        walk(family["root"])
    return found


# The tree page


def test_the_heading_and_description_are_family_modes(family: Path, public: Path) -> None:
    html = page(family, "family-tree.html")
    assert re.search(r"<h1[^>]*>\s*Our family tree\s*</h1>", html)
    assert "The ones who came before" not in text(html)
    titles = [f["title"].removesuffix("'s family") for f in tree()]
    description = re.search(r'<meta name="description" content="([^"]*)"', html)
    assert description is not None
    assert all(t in unescape(description.group(1)) for t in titles)
    assert "kept private" not in unescape(description.group(1))
    assert re.search(
        r"<h1[^>]*>\s*The ones who came before\s*</h1>", page(public, "family-tree.html")
    )


def test_the_family_bar_lists_every_family_in_order(family: Path) -> None:
    bar = element(page(family, "family-tree.html"), "aria-label", "Families on this page")
    assert re.findall(r'href="#([a-z-]+)"', bar) == [f["id"] for f in tree()]
    assert "sticky" in bar


def test_a_skip_link_leads_to_the_families(family: Path) -> None:
    html = page(family, "family-tree.html")
    assert re.search(r'<a href="#families"[^>]*>Skip to the families</a>', html)
    assert 'id="families"' in html
    assert html.index("Skip to the families") < html.index('aria-label="Families on this page"')


def test_the_generations_follow_the_creators_line_where_an_elder_had_two_children(
    family: Path,
) -> None:
    html = page(family, "family-tree.html")
    alder = element(html, "id", "alder")
    labels = re.findall(r"Generation (\d)", text(alder))
    assert sorted(set(labels)) == ["1", "2", "3", "4"]
    creator = cards(alder, CREATOR)
    assert creator
    assert "Creator of the family tree" in text(creator[0])


def test_every_other_member_with_children_has_a_closed_branch_with_counts(family: Path) -> None:
    html = page(family, "family-tree.html")
    ivy = element(html, "data-branch", "p10")
    assert " open" not in ivy[: ivy.index(">")]
    summary = text(element(ivy, "data-slot", "branch-summary"))
    assert "Example Ivy's family" in summary
    assert "2 children" in summary
    assert "6 in all" in summary  # Olive, Umber, Quince, Tansy, Sorrel, Thyme
    for member in ("p01", "p21", "b02", "p30", "p35"):
        assert element(html, "data-branch", member)


def test_branches_nest_three_deep_then_link_to_the_persons_page(family: Path) -> None:
    html = page(family, "family-tree.html")
    sorrel = element(html, "data-branch", "p14")  # Quince's branch, the third, holds Sorrel
    assert 'data-branch="p16"' not in html, "a fourth branch was nested"
    links = re.findall(r'<a href="/people/p16"[^>]*>(.*?)</a>', sorrel, flags=re.S)
    assert "See Example Sorrel's family" in [text(t) for t in links], links
    assert "Example Thyme" not in text(html)


def test_an_unnamed_partner_reads_by_relationship_never_husband_or_wife(family: Path) -> None:
    html = page(family, "family-tree.html")
    words = text(html)
    assert "Example Laurel's partner" in words
    assert "Living, kept private" not in words
    assert not re.search(r"'s (husband|wife)\b", words)
    assert "Example Hidden" not in words


def test_the_creator_card_and_never_the_keepers_words(family: Path) -> None:
    for name in ("family-tree.html", "family-tree/all.html", f"people/{CREATOR}.html"):
        words = text(page(family, name))
        assert "Creator of the family tree" in words, name
        assert "Keeper of the roots" not in words, name


def test_the_line_badge_is_on_the_creators_ancestors_only(family: Path) -> None:
    html = page(family, "family-tree/all.html")
    ancestors = {"a01", "a02", "a03", "a04", "p04", "p05", "b01", "p20"}
    for person in everyone():
        for card in cards(html, person):
            assert ("Example Rowan's line" in text(card)) == (person in ancestors), person


def test_a_partner_shows_the_family_they_come_from(family: Path) -> None:
    html = page(family, "family-tree.html")
    hazel = cards(element(html, "id", "alder"), "p05")[0]
    assert re.search(
        r'<a href="/family-tree#hawthorn"[^>]*>\s*from Example Hawthorn\'s family\s*</a>',
        unescape(hazel),
    )


def test_every_join_is_listed_and_links_to_its_couple(family: Path) -> None:
    html = page(family, "family-tree.html")
    willow = element(html, "id", "willow")
    joins = re.findall(r'<a href="([^"]+)"[^>]*data-join[^>]*>(.*?)</a>', willow, flags=re.S)
    assert [text(t) for _, t in joins] == [
        "Joins Example Alder's family at Example Olive and Example Pine",
        "Joins Example Alder's family at Example Kale and Example Cress",
    ]
    # Olive's couple sits in Ivy's closed branch, so its link opens the page with every branch
    # open; Kale's couple is on the page as it opens.
    assert [href for href, _ in joins] == ["/family-tree/all#person-p12", "#person-p19"]
    assert 'id="person-p12"' in page(family, "family-tree/all.html")
    yew = element(html, "id", "yew")
    assert "Joins Example Hawthorn's family at Example Kestrel and Example Lupin" in text(yew)


def test_the_all_page_opens_every_branch_and_links_back(family: Path) -> None:
    html = page(family, "family-tree/all.html")
    branches = re.findall(r"<details\b[^>]*>", html)
    assert branches
    assert all(re.search(r"\bopen\b", b) for b in branches)
    assert re.search(r'<a href="/family-tree"[^>]*>Close every branch</a>', html)
    assert re.search(
        r'<a href="/family-tree/all"[^>]*>Open every branch</a>', page(family, "family-tree.html")
    )


def test_no_page_names_a_former_partner_without_consent(family: Path) -> None:
    for path in family.rglob("*.html"):
        words = text(path.read_text(encoding="utf-8"))
        assert [n for n in NEVER if n in words] == [], path.name


# Person pages


def test_every_person_has_a_page_and_public_mode_has_none(family: Path, public: Path) -> None:
    ids = set(everyone())
    assert {p.stem for p in (family / "people").glob("*.html")} == ids
    assert not (public / "people").exists()
    assert not (public / "people.html").exists()
    assert not (public / "family-tree" / "all.html").exists()


def test_a_person_page_has_a_breadcrumb_and_the_ways_on(family: Path) -> None:
    html = page(family, "people/p12.html")
    crumbs = element(html, "aria-label", "Breadcrumb")
    assert text(crumbs) == "Family tree / Example Alder's family / Generation 4"
    assert re.search(r'<a href="/people/p08"[^>]*>Back to Example Rowan</a>', html)
    assert re.search(r'<a href="/family-tree/all#person-p12"[^>]*>See in the tree</a>', html)
    assert re.search(r'<a href="/people"[^>]*>Everyone</a>', html)
    assert "Back to Example Rowan" not in text(page(family, f"people/{CREATOR}.html"))


def test_a_person_page_shows_parents_couple_children_and_siblings(family: Path) -> None:
    html = page(family, "people/p12.html")
    for section, people in {
        "parents": ["p10", "p11"],
        "couple": ["p12", "p13"],
        "children": ["p14", "p15", "p17"],
        "siblings": ["p18"],
    }.items():
        part = element(html, "data-section", section)
        assert [p for p in people if f'data-person="{p}"' not in part] == [], section
    couple = element(html, "data-section", "couple")
    assert "from Example Willow's family" in text(couple)


def test_in_numbers_shows_only_what_is_not_zero(family: Path) -> None:
    ivy = text(element(page(family, "people/p10.html"), "data-section", "numbers"))
    assert re.search(r"Children 2\b", ivy)
    assert re.search(r"Grandchildren 2\b", ivy)
    assert "Brothers and sisters 6" in ivy
    assert "Families" not in ivy
    tansy = page(family, "people/p17.html")
    numbers = text(element(tansy, "data-section", "numbers"))
    assert "Children" not in numbers
    assert "Grandchildren" not in numbers
    assert "Brothers and sisters 1" in numbers


# Everyone


def test_everyone_lists_each_person_once_with_a_working_letter_index(family: Path) -> None:
    html = page(family, "people.html")
    index = element(html, "aria-label", "Letters")
    letters = re.findall(r'href="#letter-([A-Z])"', index)
    assert letters
    assert all(f'id="letter-{letter}"' in html for letter in letters)
    by_family = element(html, "data-section", "by-family")
    linked = re.findall(r'href="/people/([a-z0-9]+)"', by_family)
    assert sorted(set(linked)) == sorted(everyone())
    named = [e["en"] for e in everyone().values() if e.get("en") and not e.get("unnamed")]
    a_to_z = text(element(html, "id", "a-to-z-list"))
    assert all(name in a_to_z for name in named)


# The stylesheet and the build


def stylesheets(html: str) -> list[str]:
    return re.findall(r'<link rel="stylesheet" href="/(_astro/[^"]+\.css)"', html)


def defined_classes(css: str) -> set[str]:
    names = re.findall(r"\.((?:\\.|[A-Za-z0-9_-])+)", css)
    return {re.sub(r"\\(.)", r"\1", name) for name in names}


def test_every_class_on_a_family_page_is_defined_in_its_stylesheets(family: Path) -> None:
    hooks = {"group/branch"}
    for name in ("family-tree.html", "family-tree/all.html", "people/p12.html", "people.html"):
        html = page(family, name)
        css = "".join((family / sheet).read_text(encoding="utf-8") for sheet in stylesheets(html))
        defined = defined_classes(css) | hooks
        used = {
            c for value in re.findall(r'class="([^"]*)"', html) for c in unescape(value).split()
        }
        assert sorted(used - defined) == [], name


def own_and_site_stylesheets(family: Path) -> tuple[str, str]:
    """The stylesheet only family pages load, and the site's own, from a family build."""
    site = stylesheets(page(family, "index.html"))
    own = [s for s in stylesheets(page(family, "family-tree.html")) if s not in site]
    assert len(own) == 1, own
    assert len(site) == 1, site
    return (
        (family / own[0]).read_text(encoding="utf-8"),
        (family / site[0]).read_text(encoding="utf-8"),
    )


def layer_order(css: str) -> list[str]:
    """The cascade layers in the order they first appear, which fixes their precedence."""
    seen: list[str] = []
    for m in re.finditer(r"@layer ([a-z, ]+)[;{]", css):
        for name in m.group(1).replace(" ", "").split(","):
            if name not in seen:
                seen.append(name)
    return seen


def top_level_blocks(css: str) -> list[str]:
    """The prelude of every block at the top of a stylesheet, such as "@layer utilities"."""
    preludes, depth, start = [], 0, 0
    for i, char in enumerate(css):
        if char == "{":
            if depth == 0:
                preludes.append(css[start:i].strip())
            depth += 1
        elif char == "}":
            depth -= 1
            start = i + 1 if depth == 0 else start
        elif char == ";" and depth == 0:
            start = i + 1
    return preludes


def test_the_family_stylesheet_sits_in_the_sites_own_layers(family: Path) -> None:
    """Unlayered rules beat every layered one, so a family utility such as .flex would show the
    phone menu on wide screens over the site's layered lg:hidden; and a layer's place is fixed
    where it first appears, so the file states the site's order before anything else."""
    own, site = own_and_site_stylesheets(family)
    assert layer_order(own) == layer_order(site)
    assert layer_order(own)[-1] == "utilities"
    css = re.sub(r"/\*.*?\*/", "", own, flags=re.S)
    outside = [p for p in top_level_blocks(css) if not p.startswith(("@layer", "@property"))]
    assert outside == [], outside


def test_every_public_page_links_only_the_sites_own_stylesheet(public: Path) -> None:
    """Importing a family component would put its stylesheet on a public page even unshown, so
    public mode reaches family code only through "@tree-page". File names carry a hash of their
    content, so the test compares each page with the home page's, never with a family build's."""
    site = stylesheets(page(public, "index.html"))
    assert len(site) == 1, site
    for path in public.rglob("*.html"):
        assert stylesheets(path.read_text(encoding="utf-8")) == site, path.name


def test_the_family_build_passes_the_built_site_check(family: Path) -> None:
    done = subprocess.run(
        [sys.executable, "-B", str(CHECK), str(family)],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr
