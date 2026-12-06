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
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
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
    """The page as someone not linked to a person in the tree sees it: without the viewers' parts,
    which tests/test_family_viewers.py checks."""
    html = (out / name).read_text(encoding="utf-8")
    theirs = r'<(p|a|span)\b[^>]*\sdata-for-viewer="[a-z0-9]+"[^>]*>.*?</\1>'
    return re.sub(theirs, "", html, flags=re.S)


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
    assert not (public / "family-tree.html").exists(), "the public site shows no tree"


def test_the_family_bar_lists_only_the_top_level_families(family: Path) -> None:
    """A family is top level when it holds the creator or one of the creator's ancestors."""
    bar = element(page(family, "family-tree.html"), "aria-label", "Families on this page")
    assert re.findall(r'href="#([a-z-]+)"', bar) == ["alder", "hawthorn"]
    assert "sticky" in bar


def test_the_family_bar_wraps_rather_than_scrolling_sideways(family: Path) -> None:
    """On a phone every family's name stays in view: the bar wraps onto a second line."""
    bar = element(page(family, "family-tree.html"), "aria-label", "Families on this page")
    classes = re.search(r'class="([^"]*)"', bar)
    assert classes is not None
    assert "flex-wrap" in classes.group(1).split()
    assert "overflow-x-auto" not in classes.group(1).split()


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
    assert "2 known children" in summary  # Ivy's child list is not marked complete
    assert "6 in all" in summary  # Olive, Umber, Quince, Tansy, Sorrel, Thyme
    # Yarrow (p35) is in Willow's family, a branch two levels down: a link, not a branch.
    for member in ("p01", "p21", "b02", "p30"):
        assert element(html, "data-branch", member)


def test_branches_nest_three_deep_then_link_to_the_persons_page(family: Path) -> None:
    html = page(family, "family-tree.html")
    sorrel = element(html, "data-branch", "p14")  # Quince's branch, the third, holds Sorrel
    assert 'data-branch="p16"' not in html, "a fourth branch was nested"
    links = re.findall(r'<a href="/people/p16"[^>]*>(.*?)</a>', sorrel, flags=re.S)
    assert "See Example Sorrel's family" in [text(t) for t in links], links
    assert "Example Thyme" not in text(html)


@pytest.mark.parametrize("name", ["family-tree.html", "family-tree/all.html"])
def test_a_branch_pill_shrinks_to_its_column(family: Path, name: str) -> None:
    """Each branch's pill and "See ..." link is fit-content, never max-content: a max-content
    width is also its narrowest, so a deep branch's column could not shrink below the whole pill,
    and at 390 px the third level ran past its card and the all-open page scrolled sideways."""
    html = page(family, name)
    pills = re.findall(r'<summary\b[^>]*data-slot="branch-summary"[^>]*>', html)
    pills += re.findall(r"<a\b[^>]*>(?=\s*See )", html)
    assert len(pills) > 5, name
    for pill in pills:
        classes = re.search(r'class="([^"]*)"', pill)
        assert classes is not None, pill
        assert "w-fit" in classes.group(1).split(), pill
        assert "w-max" not in classes.group(1).split(), pill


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


def test_every_join_between_top_level_families_is_listed_and_links_to_its_couple(
    family: Path,
) -> None:
    html = page(family, "family-tree.html")
    hawthorn = element(html, "id", "hawthorn")
    joins = re.findall(r'<a href="([^"]+)"[^>]*data-join[^>]*>(.*?)</a>', hawthorn, flags=re.S)
    assert [(href, text(t)) for href, t in joins] == [
        ("#person-p04", "Joins Example Alder's family at Example Garnet and Example Hazel")
    ]
    assert text(html).count("Joins ") == 1


def test_a_partners_own_family_opens_as_a_branch_under_their_card(family: Path) -> None:
    """Willow's and Yew's families hold no one on the creator's line, so each opens, closed, under
    the card of the partner who comes from it, not as a section with a "Joins" line."""
    html = page(family, "family-tree.html")
    assert 'id="willow"' not in html
    assert 'id="yew"' not in html
    olive = element(html, "id", "person-p12")  # Olive and Pine, in Ivy's branch
    willow = element(olive, "data-family-branch", "willow")
    assert not re.search(r"\bopen\b", willow[: willow.index(">")])
    summary = text(element(willow, "data-slot", "branch-summary"))
    assert "Example Willow's family" in summary
    assert "8 people" in summary
    assert html.count('data-family-branch="willow"') == 1
    kestrel = element(html, "id", "person-p23")  # Kestrel and Lupin, in Iris's branch
    assert 'data-family-branch="yew"' in kestrel


def test_a_second_partner_from_the_same_family_links_to_its_branch(family: Path) -> None:
    kale = element(page(family, "family-tree.html"), "id", "person-p19")  # Kale and Cress
    links = re.findall(
        r'<a href="/family-tree/all#family-willow"[^>]*>(.*?)</a>', kale, flags=re.S
    )
    assert [text(t) for t in links] == ["See Example Willow's family"]
    assert 'id="family-willow"' in page(family, "family-tree/all.html")


def test_a_family_branch_keeps_the_nesting_rule(family: Path) -> None:
    """Pine's family opens two levels down, so Yarrow's children would be a fourth: a link."""
    willow = element(page(family, "family-tree/all.html"), "data-family-branch", "willow")
    assert 'data-branch="p35"' not in willow
    links = re.findall(r'<a href="/people/p35"[^>]*>(.*?)</a>', willow, flags=re.S)
    assert "See Example Yarrow's family" in [text(t) for t in links]


def test_a_from_badge_links_to_the_family_or_its_roots_page(family: Path) -> None:
    tree = page(family, "family-tree.html")
    pine = cards(element(tree, "id", "person-p12"), "p13")[0]
    assert re.search(r'<a href="/people/p33"[^>]*>\s*from Example Willow&#39;s family', pine)
    hazel = cards(element(tree, "id", "alder"), "p05")[0]
    assert re.search(
        r'<a href="/family-tree#hawthorn"[^>]*>\s*from Example Hawthorn&#39;s family', hazel
    )
    olive = element(page(family, "people/p12.html"), "data-section", "couple")
    assert re.search(r'<a href="/people/p33"[^>]*>\s*from Example Willow&#39;s family', olive)
    garnet = element(page(family, "people/p04.html"), "data-section", "couple")
    assert re.search(r'<a href="/people/b01"[^>]*>\s*from Example Hawthorn&#39;s family', garnet)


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


def test_a_breadcrumb_leads_to_a_branch_familys_branch(family: Path) -> None:
    """Yarrow's family is a branch under Pine's card, not a section, so the breadcrumb opens it."""
    crumbs = element(page(family, "people/p35.html"), "aria-label", "Breadcrumb")
    assert re.search(
        r'<a href="/family-tree/all#family-willow"[^>]*>Example Willow&#39;s family</a>', crumbs
    )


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


def test_an_empty_children_section_is_left_out(family: Path) -> None:
    assert 'data-section="children"' not in page(family, "people/p17.html")  # Tansy has none
    assert 'data-section="children"' in page(family, "people/p12.html")


def test_the_creator_badge_shows_once_on_the_creators_own_page(family: Path) -> None:
    assert text(page(family, f"people/{CREATOR}.html")).count("Creator of the family tree") == 1
    assert "Creator of the family tree" in text(page(family, "family-tree.html"))
    parent = element(page(family, "people/p04.html"), "data-section", "children")
    assert "Creator of the family tree" in text(parent)


def test_in_numbers_shows_only_what_is_not_zero(family: Path) -> None:
    ivy = text(element(page(family, "people/p10.html"), "data-section", "numbers"))
    assert re.search(r"Known children 2\b", ivy)  # Ivy's list is not marked complete
    assert re.search(r"Grandchildren 2\b", ivy)
    assert "Known brothers and sisters 6" in ivy  # her parents' list is not complete
    assert "Families" not in ivy
    tansy = page(family, "people/p17.html")
    numbers = text(element(tansy, "data-section", "numbers"))
    assert "Children" not in numbers
    assert "Grandchildren" not in numbers
    assert "Known brothers and sisters 1" in numbers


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


# Colours for men, women and not recorded (the addendum of the 2026-11-30 decision record)

GENDERED = {"man": "p13", "woman": "p10", "none": "p41"}  # living: Pine, Ivy, Lovage
COLOUR = {"man": "kaveri", "woman": "temple", "none": "unrecorded"}
HIDDEN = {"man": "man", "woman": "woman", "none": "gender not recorded"}
ROLE_WORDS = re.compile(r"\b(Husband|Wife|Son|Daughter)\b")


def opening(html: str) -> str:
    return html[: html.index(">") + 1]


def avatar(html: str) -> str:
    found = re.search(r'<span[^>]*data-slot="avatar"[^>]*>', html)
    assert found is not None, "no avatar"
    return found.group(0)


def hidden(html: str) -> list[str]:
    return [t.strip() for t in re.findall(r'<span class="sr-only">([^<]*)</span>', html)]


@pytest.mark.parametrize("name", ["family-tree.html", "family-tree/all.html"])
def test_each_row_shows_its_gender_by_edge_ring_and_hidden_text(family: Path, name: str) -> None:
    html = page(family, name)
    for gender, person in GENDERED.items():
        rows = cards(html, person)
        assert rows, person
        for row in rows:
            assert f'data-gender="{gender}"' in opening(row), person
            assert f"var(--color-{COLOUR[gender]})" in opening(row), person
            ring = avatar(row)
            if gender == "none":
                assert "border-dashed" in ring, person
                assert "border-unrecorded" in ring, person
            else:
                assert f"ring-{COLOUR[gender]}" in ring, person
                assert f"bg-{gender}" not in ring, person
            assert HIDDEN[gender] in hidden(row), person


def test_the_unnamed_partner_is_not_recorded(family: Path) -> None:
    rows = cards(page(family, "family-tree/all.html"), "p07")
    assert rows
    for row in rows:
        assert 'data-gender="none"' in opening(row)


def test_the_deceased_keep_their_avatar_and_gain_the_edge(family: Path) -> None:
    html = page(family, "family-tree.html")
    for person, gender in (("a01", "man"), ("a02", "woman")):
        row = cards(html, person)[0]
        assert f'data-gender="{gender}"' in opening(row)
        assert f"var(--color-{COLOUR[gender]})" in opening(row)
        assert f"bg-{gender}" in avatar(row)
        assert not ROLE_WORDS.search(text(row)), person  # no role words for anyone (VG-14)


def test_the_creator_keeps_the_gold_ring_and_gains_the_edge(family: Path) -> None:
    row = cards(page(family, "family-tree.html"), CREATOR)[0]
    assert 'data-gender="man"' in opening(row)
    assert "var(--color-kaveri)" in opening(row)
    assert "creator-ring" in avatar(row)


def test_a_living_person_with_a_gender_carries_no_role_word(family: Path) -> None:
    html = page(family, "family-tree/all.html")
    for person in ("p13", "p10", CREATOR):
        for row in cards(html, person):
            assert not ROLE_WORDS.search(text(row)), person


def test_the_person_page_and_everyone_say_the_gender_to_screen_readers(family: Path) -> None:
    for gender, person in GENDERED.items():
        header = element(page(family, f"people/{person}.html"), "data-slot", "card")
        assert HIDDEN[gender] in hidden(header), person
    everyone_page = page(family, "people.html")
    for gender, person in GENDERED.items():
        chip = re.search(rf'<a href="/people/{person}"[^>]*>.*?</a>', everyone_page, flags=re.S)
        assert chip is not None, person
        assert HIDDEN[gender] in hidden(chip.group(0)), person


INNER_RING = ("outline-temple", "-outline-offset-4")  # a thin second ring inside the red one


def shape(ring: str) -> str:
    """What an avatar's outline says without colour: a double, a dashed or a single ring."""
    if all(c in ring for c in INNER_RING):
        return "double"
    assert "outline-" not in ring, ring
    return "dashed" if "border-dashed" in ring else "single"


SHAPE = {"man": "single", "woman": "double", "none": "dashed"}


def test_a_woman_has_a_double_ring_a_man_a_single_one_and_not_recorded_a_dashed_one(
    family: Path,
) -> None:
    """Told apart without colour too (SC 1.4.1), the deceased (a01, a02) as the living."""
    people = GENDERED | {"deceased man": "a01", "deceased woman": "a02"}
    for name in ("family-tree.html", "family-tree/all.html"):
        html = page(family, name)
        for gender, person in people.items():
            for row in cards(html, person):
                assert shape(avatar(row)) == SHAPE[gender.split()[-1]], (name, person)
    everyone_page = page(family, "people.html")
    for gender, person in GENDERED.items():
        header = element(page(family, f"people/{person}.html"), "data-slot", "card")
        assert shape(avatar(header)) == SHAPE[gender], person
        chip = re.search(rf'<a href="/people/{person}"[^>]*>.*?</a>', everyone_page, flags=re.S)
        assert chip is not None, person
        assert shape(avatar(chip.group(0))) == SHAPE[gender], person


@pytest.mark.parametrize(
    "name", ["family-tree.html", "family-tree/all.html", "people/p10.html", "people.html"]
)
def test_the_colour_legend_names_the_three(family: Path, name: str) -> None:
    """Each word has a small avatar beside it with the ring of its kind: colour and shape."""
    legend = element(page(family, name), "data-legend", "gender")
    assert text(legend) == "Man Woman Not recorded"
    marks = re.findall(r'<span[^>]*data-slot="avatar"[^>]*>', legend)
    assert [next(c for c in COLOUR.values() if c in m) for m in marks] == list(COLOUR.values())
    assert [shape(m) for m in marks] == list(SHAPE.values())


def luminance(colour: str) -> float:
    """WCAG 2.2's relative luminance of a #rgb or #rrggbb colour."""
    hex6 = colour[1:] if len(colour) == 7 else "".join(c * 2 for c in colour[1:])
    channels = [int(hex6[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def test_the_three_colours_pass_non_text_contrast_on_a_card(family: Path) -> None:
    """WCAG 2.2 SC 1.4.11: a ring or an edge needs 3:1 against its card, in both schemes.

    Every colour is written once as light-dark(light, dark). For the browsers the build still
    serves, it writes each one as lightningcss's two variables, which color-scheme switches; the
    built stylesheet is read for both values. tests/test_colour_contrast.py checks every other pair
    from the source.
    """
    own, site = own_and_site_stylesheets(family)
    found = re.findall(
        r"--color-([a-z-]+):\s*var\(--lightningcss-light,\s*(#[0-9a-f]{3,6})\)\s*"
        r"var\(--lightningcss-dark,\s*(#[0-9a-f]{3,6})\)",
        site + own,
    )
    tokens = {name: (light, dark) for name, light, dark in found}
    for scheme in (0, 1):
        for name in COLOUR.values():
            for ground in ("card", "sand"):
                ratio = contrast(tokens[name][scheme], tokens[ground][scheme])
                assert ratio >= 3, (name, ground, scheme)


# The reviewer's fixes of 2026-11-30 (the second addendum of the 2026-11-30 decision record)

TREE_PAGES = ["family-tree.html", "family-tree/all.html"]
THIS_YEAR = datetime.now(
    UTC
).year  # the build's year; a run across New Year's midnight may fail once


def all_family_pages(family: Path) -> list[str]:
    names = [*TREE_PAGES, "people.html"]
    names += [f"people/{p.name}" for p in sorted((family / "people").glob("*.html"))]
    return names


def rows(html: str) -> list[str]:
    """Every person's row on the page, from its opening tag."""
    out = []
    for m in re.finditer(r'data-person="([^"]+)"', html):
        start = html.rfind("<", 0, m.start())
        out.append(element(html[start:], "data-person", m.group(1)))
    return out


@pytest.mark.parametrize("name", ["family-tree.html", "family-tree/all.html", "people.html"])
def test_no_role_words_on_any_row(family: Path, name: str) -> None:
    """Not everyone marries: no "Husband", "Wife", "Son" or "Daughter", living or deceased."""
    for row in rows(page(family, name)):
        assert not ROLE_WORDS.search(text(row)), text(row)


def test_no_role_words_on_any_person_page(family: Path) -> None:
    for name in all_family_pages(family)[3:]:
        for row in rows(page(family, name)):
            assert not ROLE_WORDS.search(text(row)), (name, text(row))


def test_unknown_years_read_years_not_recorded(family: Path) -> None:
    html = page(family, "family-tree.html")
    assert "Years not recorded" in text(cards(html, CREATOR)[0])  # living, no year
    assert "Years not recorded" in text(cards(page(family, "family-tree/all.html"), "b02")[0])
    assert "Years unknown" not in text(html)
    assert "1936 to 2001" in text(cards(html, "a06")[0])  # the deceased keep their years


def couple(html: str, born_in: str) -> str:
    return element(html, "data-couple", born_in)


@pytest.mark.parametrize("name", TREE_PAGES)
@pytest.mark.parametrize(
    ("born_in", "joined", "source"),
    [
        ("a01", "a02", None),  # an ancestor's partner joined the family too
        ("p04", "p05", "Example Hawthorn's family"),
        ("p08", "p09", "Example Sloe's family"),
        ("p12", "p13", "Example Willow's family"),
    ],
)
def test_the_born_in_person_is_the_main_card_and_the_partner_joined(
    family: Path, name: str, born_in: str, joined: str, source: str | None
) -> None:
    html = couple(page(family, name), born_in)
    main = element(html, "data-card", "born-in")
    attached = element(html, "data-card", "joined")
    assert f'data-person="{born_in}"' in main
    assert f'data-person="{joined}"' not in main
    assert f'data-person="{joined}"' in attached
    assert "Joined the family" in text(attached)
    if source:
        assert f"from {source}" in text(attached)
    assert "Joined the family" not in text(main)


def test_in_a_partners_own_family_they_are_born_in(family: Path) -> None:
    """Pine joined the Alder family and was born into the Willow family, under his card."""
    html = page(family, "family-tree/all.html")
    willow = element(html, "data-family-branch", "willow")
    assert 'data-person="p33"' in element(couple(willow, "p33"), "data-card", "born-in")
    assert 'data-person="p34"' in element(couple(willow, "p33"), "data-card", "joined")
    pine = element(willow, "data-person", "p13")
    assert 'data-place="born-in"' in opening(pine)


def test_a_person_page_marks_the_partner_joined(family: Path) -> None:
    garnet = element(page(family, "people/p04.html"), "data-section", "couple")
    assert 'data-person="p05"' in element(garnet, "data-card", "joined")
    hazel = page(family, "people/p05.html")
    with_partner = element(hazel, "data-section", "couple")
    assert 'data-person="p04"' in element(with_partner, "data-card", "born-in")
    assert 'data-person="p05"' in element(with_partner, "data-card", "joined")
    assert "Joined Example Alder's family" in text(element(hazel, "data-slot", "card"))


def test_everyone_lists_each_partner_with_the_person_they_joined(family: Path) -> None:
    html = page(family, "people.html")
    alder = element(html, "data-family", "alder")
    garnet = element(alder, "data-member", "p04")
    assert 'href="/people/p05"' in element(garnet, "data-joined", "p05")
    assert "joined" in text(element(garnet, "data-joined", "p05")).lower()
    members = re.findall(r'data-member="([^"]+)"', alder)
    for joined in ("p05", "p09", "a02"):
        assert joined not in members
    hawthorn = element(html, "data-family", "hawthorn")
    assert 'data-member="p05"' in hawthorn  # born into her own family


def test_counts_say_known_unless_the_list_is_complete(family: Path) -> None:
    html = page(family, "family-tree.html")
    alder = element(html, "id", "alder")
    counts = [
        text(c) for c in re.findall(r"<span[^>]*data-count[^>]*>.*?</span>", alder, flags=re.S)
    ]
    assert counts[:3] == ["1", "2", "7 known"]  # Alder's list is complete; Cedar's is not
    assert "More may not be recorded." in text(alder)
    poppy = text(element(element(html, "data-branch", "p30"), "data-slot", "branch-summary"))
    assert "1 child" in poppy  # Poppy's list is complete
    assert "known" not in poppy


def test_a_person_page_counts_children_the_same_way(family: Path) -> None:
    alder = page(family, "people/a01.html")
    assert "Their children · 2" in text(element(alder, "data-section", "children"))
    assert "More may not be recorded." not in text(alder)
    ivy = page(family, "people/p10.html")
    assert "Their children · 2 known" in text(element(ivy, "data-section", "children"))
    assert "More may not be recorded." in text(element(ivy, "data-section", "children"))
    assert "Known children 2" in text(element(ivy, "data-section", "numbers"))


def test_birth_years_show_the_actual_and_official_year_and_the_age(family: Path) -> None:
    html = page(family, "family-tree/all.html")
    quince = text(cards(html, "p14")[0])
    assert f"Born 1993 · officially 1994 · turns {THIS_YEAR - 1993} this year" in quince
    assert f"Born 1968 · turns {THIS_YEAR - 1968} this year" in text(cards(html, "p03")[0])
    assert "turns" not in text(cards(html, "a06")[0])  # the deceased
    assert "turns" not in text(cards(html, "a03")[0])  # an estimate


NAME_LINK = re.compile(r'<a href="/people/[a-z0-9]+" class="([^"]*font-heading[^"]*)"')
CONTROL = re.compile(r'<(?:summary\b[^>]*data-slot="branch-summary"|a\b[^>]*(?=>\s*See ))[^>]*>')


@pytest.mark.parametrize("name", [*TREE_PAGES, "people/p10.html"])
def test_name_links_and_branch_controls_are_big_enough_to_tap(family: Path, name: str) -> None:
    """WCAG 2.2 SC 2.5.8: at least 24 by 24, 44 px tall on phones; the browser measures it."""
    html = page(family, name)
    for row in rows(html):
        for classes in NAME_LINK.findall(row):
            assert "min-h-11" in classes.split(), classes
            assert "sm:min-h-6" in classes.split(), classes
    controls = CONTROL.findall(html) if name in TREE_PAGES else []  # branches are on the tree
    if name in TREE_PAGES:
        assert controls
    for control in controls:
        assert "min-h-11" in control.split(), control
        assert "sm:min-h-8" in control.split(), control


@pytest.mark.parametrize("name", ["auth/sign-in.html", "auth/not-allowed.html"])
def test_the_sign_in_pages_name_the_creator(family: Path, name: str) -> None:
    words = text(page(family, name))
    assert "the creator of the family tree" in words
    assert "keeper" not in words.lower()


@pytest.mark.parametrize(
    ("person", "relation"),
    [
        ("p09", "Example Rowan's partner"),
        ("p04", "Example Rowan's father"),
        ("p05", "Example Rowan's mother"),
        ("p06", "Example Rowan's sister"),
        ("a03", "Example Rowan's grandfather"),
        ("a02", "Example Rowan's great-grandmother"),
        ("p01", "Example Rowan's uncle"),
        ("p10", "Example Rowan's aunt"),
        ("p41", "Example Rowan's parent's sibling"),  # gender not recorded
        ("a05", "Example Rowan's great-uncle"),
        ("p21", "Example Rowan's aunt"),  # through the mother's family
        ("p03", "Example Rowan's cousin"),
        ("p23", "Example Rowan's cousin"),
        ("p14", "Example Rowan's cousin once removed"),
        ("p16", "Example Rowan's cousin twice removed"),
        ("p51", "Example Rowan's niece"),
        ("p07", "Example Rowan's sister's partner"),
        ("p02", "Example Rowan's uncle's partner"),
        ("p50", "Example Nettle's brother"),  # the partner's own family
        ("p48", "Example Nettle's father"),
    ],
)
def test_a_person_page_says_how_they_relate_to_the_creator(
    family: Path, person: str, relation: str
) -> None:
    line = element(page(family, f"people/{person}.html"), "data-slot", "relation")
    assert text(line) == relation


@pytest.mark.parametrize("person", [CREATOR, "p35", "p33"])
def test_no_relation_line_where_none_can_be_worked_out(family: Path, person: str) -> None:
    assert 'data-slot="relation"' not in page(family, f"people/{person}.html")


# The reviewer's second look (2026-11-30)


def test_someone_without_a_partner_shows_their_card_without_a_heading(family: Path) -> None:
    html = page(family, "people/p17.html")  # Tansy, no partner
    assert "On their own" not in text(html)
    alone = element(html, "data-section", "couple")
    assert 'data-person="p17"' in alone
    assert "<h2" not in alone
    assert "With their partner" in text(
        element(page(family, "people/p12.html"), "data-section", "couple")
    )


def test_brothers_and_sisters_are_left_out_when_there_are_none(family: Path) -> None:
    html = page(family, "people/p51.html")  # Wisteria, an only child
    assert 'data-section="siblings"' not in html
    assert "Brothers and sisters" not in text(html)


def test_brothers_and_sisters_say_known_unless_the_parents_list_is_complete(family: Path) -> None:
    ivy = element(page(family, "people/p10.html"), "data-section", "siblings")
    assert "Brothers and sisters · 6 known" in text(ivy)
    assert "More may not be recorded." in text(ivy)
    cedar = element(page(family, "people/a03.html"), "data-section", "siblings")
    assert "Brothers and sisters · 1" in text(cedar)
    assert "known" not in text(cedar)
    numbers = text(element(page(family, "people/a03.html"), "data-section", "numbers"))
    assert re.search(r"(?<!Known )Brothers and sisters 1\b", numbers)


def test_the_family_bar_is_solid_and_sticks_only_below_a_one_row_header(family: Path) -> None:
    """Under 640 px and from 1024 px the header is one row, 74 and 88 px tall with its 12 px offset
    (measured); in between it wraps, so the bar scrolls with the page, never hiding under it."""
    bar = element(page(family, "family-tree.html"), "aria-label", "Families on this page")
    classes = re.search(r'class="([^"]*)"', bar)
    assert classes is not None
    names = classes.group(1).split()
    for name in ("max-sm:sticky", "max-sm:top-[78px]", "lg:sticky", "lg:top-[96px]"):
        assert name in names, name
    # A plain "sticky" would win: the site's stylesheet makes .sticky too, same layer, later.
    assert "sticky" not in names
    own, _ = own_and_site_stylesheets(family)
    assert re.search(r"\.family-bar\{[^}]*background:var\(--color-card\)", own)


def test_turns_n_this_year_never_breaks_across_lines(family: Path) -> None:
    row = unescape(cards(page(family, "family-tree/all.html"), "p03")[0])
    assert f"turns\u00a0{THIS_YEAR - 1968}\u00a0this\u00a0year" in row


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
    preludes: list[str] = []
    depth, start = 0, 0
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


# The colour scheme switch (docs/decisions/2026-12-01-space-glass-and-two-schemes.md)

THEME_FORM = re.compile(r"<form\b[^>]*action=\"/prefs/theme\"[^>]*>.*?</form>", re.S)


def canonical(name: str) -> str:
    """A built page's address: no .html, and / for the home page."""
    path = "/" + name.removesuffix(".html")
    return "/" if path == "/index" else path.removesuffix("/index")


def test_every_family_page_has_the_switch_posting_back_to_its_own_address(family: Path) -> None:
    """Device, Light and Dark, built with Device pressed, and back holding the page's address."""
    names = sorted(str(p.relative_to(family)) for p in family.rglob("*.html"))
    assert "auth/sign-in.html" in names
    assert "people.html" in names
    for name in names:
        html = page(family, name)
        forms = THEME_FORM.findall(html)
        assert forms, name
        for form in forms:
            assert re.search(r'<form method="post" action="/prefs/theme"', form), name
            backs = re.findall(r'<input type="hidden" name="back" value="([^"]*)"', form)
            assert backs == [canonical(name)], (name, backs)
            pressed = r'name="scheme" value="([a-z]+)" aria-pressed="(true|false)"'
            buttons = re.findall(pressed, form)
            assert buttons == [("device", "true"), ("light", "false"), ("dark", "false")], name


def test_the_switch_on_phones_is_in_the_footer_only(family: Path) -> None:
    """The owner chose the footer for phones: the header keeps one row, with no compact switch."""
    html = page(family, "family-tree.html")
    places = re.findall(r'action="/prefs/theme"[^>]*data-place="([a-z]+)"', html)
    assert sorted(places) == ["footer", "header"]


def test_a_public_page_has_no_switch(public: Path) -> None:
    for p in public.rglob("*.html"):
        assert "/prefs/theme" not in p.read_text(encoding="utf-8"), p.name


@pytest.mark.parametrize("mode", ["family", "public"])
def test_every_footer_link_is_a_44px_target_on_phones_and_24px_elsewhere(
    family: Path, public: Path, mode: str
) -> None:
    """WCAG 2.2 SC 2.5.8 asks at least 24 px; phones get 44. Both builds share the footer."""
    out = family if mode == "family" else public
    names = (
        ("index.html", "family-tree.html", "privacy.html")
        if mode == "family"
        else ("index.html", "privacy.html")
    )
    for name in names:
        nav = re.search(r'<nav id="site-nav".*?</nav>', page(out, name), re.S)
        assert nav, name
        links = re.findall(r"<a\b[^>]*>", nav.group(0))
        assert len(links) >= 7, name
        for link in links:
            classes = re.search(r'class="([^"]*)"', link)
            assert classes, (name, link)
            assert {"min-h-11", "sm:min-h-6"} <= set(classes.group(1).split()), (name, link)


# Tamil names: on the family site a person's Tamil name, where their record has one, shows
# with the English wherever they are named
# (docs/decisions/2026-12-05-an-english-site-with-tamil-names.md).

TAMIL_NAMED = {"a01", "a02", "a03", "p01", "p05", "p08", "p18"}  # p18: long names, both
NO_TAMIL = "p09"


def tamil_names() -> dict[str, Entry]:
    return {i: e for i, e in everyone().items() if e.get("ta")}


def both(entry: Entry) -> re.Pattern[str]:
    """The English, a space, then the Tamil inside lang="ta": English first when read aloud."""
    en, ta = re.escape(entry["en"]), re.escape(entry["ta"])
    return re.compile(rf'{en}\s+<span lang="ta"[^>]*>{ta}</span>')


def elements(html: str, attribute: str, value: str) -> list[str]:
    """Every element whose attribute has the value, by tag balance."""
    starts = [html.rfind("<", 0, m.start()) for m in re.finditer(rf'{attribute}="{value}"', html)]
    return [element(html[start:], attribute, value) for start in starts]


def links(html: str, person: str) -> list[str]:
    return re.findall(rf'<a\b[^>]*href="/people/{person}"[^>]*>.*?</a>', html, flags=re.S)


def heading(html: str) -> str:
    found = re.search(r"<h1\b.*?</h1>", html, flags=re.S)
    assert found is not None
    return found.group()


def test_the_fixture_has_people_with_and_without_a_tamil_name() -> None:
    assert set(tamil_names()) == TAMIL_NAMED
    assert not everyone()[NO_TAMIL].get("ta")


def test_a_tamil_name_shows_with_the_english_wherever_the_person_is_named(family: Path) -> None:
    trees = [page(family, "family-tree.html"), page(family, "family-tree/all.html")]
    people = page(family, "people.html")
    a_to_z = element(people, "id", "a-to-z-list")
    for person, entry in tamil_names().items():
        name = both(entry)
        assert cards(trees[1], person), person
        for tree_page in trees:
            assert [c for c in cards(tree_page, person) if not name.search(c)] == [], person
        assert name.search(heading(page(family, f"people/{person}.html"))), person
        chips = [
            c for attr in ("data-member", "data-joined") for c in elements(people, attr, person)
        ]
        assert chips, person
        assert [c for c in chips if not name.search(c)] == [], person
        assert links(a_to_z, person), person
        assert [a for a in links(a_to_z, person) if not name.search(a)] == [], person
    # The home preview shows the first family's second and third generations: a03 has a Tamil name.
    preview = element(page(family, "index.html"), "id", "tree")
    assert both(everyone()["a03"]).search(preview)


def test_a_person_without_a_tamil_name_shows_no_empty_element(family: Path) -> None:
    tree_all = page(family, "family-tree/all.html")
    assert cards(tree_all, NO_TAMIL)
    assert [c for c in cards(tree_all, NO_TAMIL) if 'lang="ta"' in c] == []
    assert 'lang="ta"' not in heading(page(family, f"people/{NO_TAMIL}.html"))
    assert [a for a in links(page(family, "people.html"), NO_TAMIL) if 'lang="ta"' in a] == []
    preview = element(page(family, "index.html"), "id", "tree")
    assert re.search(r"Example Dahlia\s*</p>", preview), "a04 has no Tamil name"
    for path in sorted(family.rglob("*.html")):
        html = path.read_text(encoding="utf-8")
        assert re.search(r'<[^>]*\blang="ta"[^>]*>\s*</', html) is None, path.name


def test_every_tamil_word_on_the_family_site_is_inside_lang_ta(
    family: Path, tamil_outside: Callable[[str], list[str]]
) -> None:
    """WCAG 3.1.2, as on the public site; a title, meta element or attribute holds no Tamil."""
    for path in sorted(family.rglob("*.html")):
        assert tamil_outside(path.read_text(encoding="utf-8")) == [], path.name


STEP = re.compile(r"text-\(length:--step-(-?\d)\)")
UNDER = "--step--1"  # the one size of a Tamil name under a card or chip name


def step(tag: str) -> int:
    """The type-scale step a tag's classes set; the scale grows with each step at every width."""
    found = STEP.findall(tag)
    assert len(found) == 1, tag
    return int(found[0])


def names(html: str) -> list[tuple[str, str]]:
    """Each element holding a name with a Tamil name under it: its opening tag and the Tamil's."""
    pattern = r'(<(?:a|span|p)\b[^>]*>)[^<]*\s+(<span lang="ta"[^>]*>)'
    return re.findall(pattern, html)


def test_a_name_is_larger_than_the_tamil_under_it_and_the_creator_largest(family: Path) -> None:
    """Names show larger than today and the Tamil small under them (the owner, 2026-12-06)."""
    people = page(family, "people.html")
    places = {
        "the tree": page(family, "family-tree.html") + page(family, "family-tree/all.html"),
        "the Everyone chips": people.split('id="a-to-z-list"')[0],
        "the A to Z list": element(people, "id", "a-to-z-list"),
        "the home preview": element(page(family, "index.html"), "id", "tree"),
    }
    for where, html in places.items():
        found = names(html)
        assert found, where
        for name, tamil in found:
            assert f"text-(length:{UNDER})" in tamil, (where, tamil)
            assert "leading-relaxed" in tamil, (where, tamil)
            assert step(name) > step(tamil), (where, name)
    tree = places["the tree"]
    rows = re.findall(r'data-place="(born-in|joined)".*?<a\b([^>]*)>', tree, flags=re.S)
    main = {step(a) for place, a in rows if place == "born-in"}
    joined = {step(a) for place, a in rows if place == "joined"}
    creator = step(re.findall(r"<a\b[^>]*>", cards(tree, CREATOR)[0])[0])
    assert main
    assert joined
    assert creator > max(main), (creator, main)
    assert min(main) > max(joined), (main, joined)
