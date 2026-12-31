"""Family mode's tree, person pages and Everyone page, built from the made-up family in
tests/fixtures/tree/family-mode.json (the decision record of 2026-11-30 in docs/decisions/).

The tree page follows the creator's line through every family; every other member with children
gets a closed branch, nested at most three deep, after which a link leads to that person's page.
Every person has a page by id, and two pages list everyone, by name and by family. Public mode
builds none of it.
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
    theirs = r'<(p|a|span|section)\b[^>]*\sdata-for-viewer="[a-z0-9]+"[^>]*>.*?</\1>'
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


def branch_of(html: str, anchor: str) -> str:
    """The whole list item of a child: their card, and every branch that opens under it."""
    start = html.rindex('<li class="child', 0, html.index(f'id="{anchor}"'))
    classes = re.match(r'<li class="([^"]*)"', html[start:])
    assert classes is not None
    return element(html[start:], "class", classes.group(1))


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


def test_the_links_name_only_the_top_level_families(family: Path) -> None:
    """A family is top level when it holds the creator or one of the creator's ancestors."""
    links_ = element(page(family, "family-tree.html"), "aria-label", "Families on this page")
    assert re.findall(r'href="#([a-z-]+)"', links_) == ["alder", "hawthorn"]


def test_the_links_to_the_families_wrap_rather_than_scroll_sideways(family: Path) -> None:
    """On a phone every family's name stays in view: the links wrap onto a second line."""
    links_ = element(page(family, "family-tree.html"), "aria-label", "Families on this page")
    assert 'class="jump"' in opening(links_)
    assert re.search(r"\.jump\{[^}]*flex-wrap:wrap", stylesheet(family))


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
    labels = re.findall(r"(\w+) generation\b", text(alder))
    assert labels == ["First", "Second", "Third", "Fourth"]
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


def test_the_line_is_said_for_the_creators_ancestors_only(family: Path) -> None:
    html = page(family, "family-tree/all.html")
    ancestors = {"a01", "a02", "a03", "a04", "p04", "p05", "b01", "p20"}
    for person in everyone():
        for card in cards(html, person):
            said = "on the line down to Example Rowan" in text(card)
            assert said == (person in ancestors), person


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
    olive = branch_of(html, "person-p12")  # Olive and Pine, in Ivy's branch
    willow = element(olive, "data-family-branch", "willow")
    assert not re.search(r"\bopen\b", willow[: willow.index(">")])
    summary = text(element(willow, "data-slot", "branch-summary"))
    assert "Example Willow's family" in summary
    assert "8 people" in summary
    assert html.count('data-family-branch="willow"') == 1
    kestrel = branch_of(html, "person-p23")  # Kestrel and Lupin, in Iris's branch
    assert 'data-family-branch="yew"' in kestrel


def test_a_second_partner_from_the_same_family_links_to_its_branch(family: Path) -> None:
    kale = branch_of(page(family, "family-tree.html"), "person-p19")  # Kale and Cress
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
    pine = cards(branch_of(tree, "person-p12"), "p13")[0]
    assert re.search(r'<a href="/people/p33"[^>]*>\s*from Example Willow&#39;s family', pine)
    hazel = cards(element(tree, "id", "alder"), "p05")[0]
    assert re.search(
        r'<a href="/family-tree#hawthorn"[^>]*>\s*from Example Hawthorn&#39;s family', hazel
    )
    olive = element(page(family, "people/p12.html"), "data-section", "partner")
    assert re.search(r'<a href="/people/p33"[^>]*>\s*from Example Willow&#39;s family', olive)
    garnet = element(page(family, "people/p04.html"), "data-section", "partner")
    assert re.search(r'<a href="/people/b01"[^>]*>\s*from Example Hawthorn&#39;s family', garnet)


def test_the_all_page_opens_every_branch_and_links_back(family: Path) -> None:
    html = page(family, "family-tree/all.html")
    branches = re.findall(r"<details\b[^>]*>", html)
    assert branches
    assert all(re.search(r"\bopen\b", b) for b in branches)
    assert re.search(r'<a href="/family-tree"[^>]*>Close all branches</a>', html)
    assert re.search(
        r'<a href="/family-tree/all"[^>]*>Open all branches</a>', page(family, "family-tree.html")
    )


def test_no_page_names_a_former_partner_without_consent(family: Path) -> None:
    for path in family.rglob("*.html"):
        words = text(path.read_text(encoding="utf-8"))
        assert [n for n in NEVER if n in words] == [], path.name


# Person pages


def numbers(html: str) -> dict[str, str]:
    """The numbers beside someone's name: what is counted, and how many."""
    found = re.findall(r"<dt>(.*?)</dt>\s*<dd>(.*?)</dd>", html, flags=re.S)
    return {text(words): text(n) for words, n in found}


def test_every_person_has_a_page_and_public_mode_has_none(family: Path, public: Path) -> None:
    ids = set(everyone())
    assert {p.stem for p in (family / "people").glob("*.html")} == ids
    assert not (public / "people").exists()
    assert not (public / "people.html").exists()
    assert not (public / "family-tree" / "all.html").exists()


def test_a_person_page_has_a_breadcrumb_and_the_ways_on(family: Path) -> None:
    html = page(family, "people/p12.html")
    crumbs = element(html, "aria-label", "Breadcrumb")
    assert text(crumbs) == "Family tree Example Alder's family"
    assert re.search(r'<a href="/people/p08"[^>]*>Back to Example Rowan</a>', html)
    assert re.search(r'<a href="/family-tree/all#person-p12"[^>]*>See in the tree</a>', html)
    assert 'href="/people"' in element(html, "aria-label", "Family")
    assert "Back to Example Rowan" not in text(page(family, f"people/{CREATOR}.html"))


def test_a_breadcrumb_leads_to_a_branch_familys_branch(family: Path) -> None:
    """Yarrow's family is a branch under Pine's card, not a section, so the breadcrumb opens it."""
    crumbs = element(page(family, "people/p35.html"), "aria-label", "Breadcrumb")
    assert re.search(
        r'<a href="/family-tree/all#family-willow"[^>]*>Example Willow&#39;s family</a>', crumbs
    )


def test_a_person_page_shows_parents_partner_children_and_siblings(family: Path) -> None:
    html = page(family, "people/p12.html")
    for section, people in {
        "parents": ["p10", "p11"],
        "partner": ["p13"],
        "children": ["p14", "p15", "p17"],
        "siblings": ["p18"],
    }.items():
        part = element(html, "data-section", section)
        assert [p for p in people if f'data-person="{p}"' not in part] == [], section
    assert "from Example Willow's family" in text(element(html, "data-section", "partner"))


def test_an_empty_children_section_is_left_out(family: Path) -> None:
    assert 'data-section="children"' not in page(family, "people/p17.html")  # Tansy has none
    assert 'data-section="children"' in page(family, "people/p12.html")


def test_the_creator_badge_shows_once_on_the_creators_own_page(family: Path) -> None:
    assert text(page(family, f"people/{CREATOR}.html")).count("Creator of the family tree") == 1
    assert "Creator of the family tree" in text(page(family, "family-tree.html"))
    parent = element(page(family, "people/p04.html"), "data-section", "children")
    assert "Creator of the family tree" in text(parent)


def test_the_numbers_show_only_what_is_not_zero(family: Path) -> None:
    ivy = numbers(page(family, "people/p10.html"))
    # Neither Ivy's list nor her parents' is marked complete.
    assert ivy == {"known children": "2", "grandchildren": "2", "known brothers and sisters": "6"}
    assert numbers(page(family, "people/p17.html")) == {"known brother or sister": "1"}  # Tansy


# Everyone


def test_a_person_is_once_in_the_list_by_name_the_unnamed_at_the_end(family: Path) -> None:
    html = page(family, "people.html")
    listed = re.findall(r'data-entry="([^"]+)"', html)
    assert sorted(listed) == sorted(everyone())  # each once, also someone of two families
    unnamed = {i for i, e in everyone().items() if e.get("unnamed") or not e.get("en")}
    assert unnamed
    assert set(listed[-len(unnamed) :]) == unnamed
    names_ = [everyone()[i]["en"] for i in listed[: -len(unnamed)]]
    assert names_ == sorted(names_)


def test_the_list_by_name_has_a_working_letter_index(family: Path) -> None:
    html = page(family, "people.html")
    targets = re.findall(r'href="#([^"]+)"', element(html, "aria-label", "Letters"))
    assert targets == ["letter-E", "unnamed"]
    assert all(f'id="{target}"' in html for target in targets)


def test_the_list_by_family_names_everyone_and_links_to_each_family(family: Path) -> None:
    html = page(family, "families.html")
    assert set(re.findall(r'data-(?:member|joined)="([^"]+)"', html)) == set(everyone())
    targets = re.findall(r'href="#([^"]+)"', element(html, "aria-label", "Families"))
    assert len(targets) == len(tree())
    assert all(f'id="{target}"' in html for target in targets)


def test_both_lists_say_about_where_the_record_does(family: Path) -> None:
    for name in ("people.html", "families.html"):
        html = page(family, name)
        attribute = "data-entry" if name == "people.html" else "data-member"
        assert "About 1880 to 1950" in text(element(html, attribute, "a01")), name


# Colours for men, women and not recorded (the addendum of the 2026-11-30 decision record)

GENDERED = {"man": "p13", "woman": "p10", "none": "p41"}  # living: Pine, Ivy, Lovage
DECEASED = {"man": "a01", "woman": "a02"}
HIDDEN = {"man": "man", "woman": "woman", "none": "gender not recorded"}
ROLE_WORDS = re.compile(r"\b(Husband|Wife|Son|Daughter)\b")


def opening(html: str) -> str:
    return html[: html.index(">") + 1]


def leaf(html: str) -> str:
    """The kind that a person's leaf shows, by the class that gives it its colour and its edge."""
    found = re.search(r'<span class="leaf (man|woman|none)" aria-hidden="true">', html)
    assert found is not None, "no leaf"
    return found.group(1)


def hidden(html: str) -> str:
    """The words for a screen reader alone."""
    found: list[str] = re.findall(r'<span class="unseen">([^<]*)</span>', html)
    return " ".join(found)


def says(gender: str, words: str) -> bool:
    return re.search(rf"\b{HIDDEN[gender]}\b", words) is not None


def test_each_row_shows_its_gender_by_leaf_and_hidden_text(family: Path) -> None:
    """The living, the deceased and the creator alike."""
    html = page(family, "family-tree/all.html")
    people = [*GENDERED.items(), *DECEASED.items(), ("man", CREATOR)]
    for gender, person in people:
        own = [c for c in cards(html, person) if 'data-place="born-in"' in opening(c)]
        assert own or gender == "woman", person
        for card in cards(html, person):
            assert f'data-gender="{gender}"' in opening(card), person
            assert says(gender, hidden(card)), person
            assert not ROLE_WORDS.search(text(card)), person
            if 'class="with"' not in opening(card):
                assert leaf(card) == gender, person


def test_the_unnamed_partner_is_not_recorded_and_has_no_letter(family: Path) -> None:
    """Nobody unnamed is given a name, nor its first letter."""
    rows_ = cards(page(family, "family-tree/all.html"), "p07")
    assert rows_
    assert all('data-gender="none"' in opening(row) for row in rows_)
    entry = element(page(family, "people.html"), "data-entry", "p07")
    assert re.search(r'<span class="leaf none" aria-hidden="true"></span>', entry)


def test_the_person_page_and_both_lists_show_and_say_the_gender(family: Path) -> None:
    lists = [("people.html", "data-entry"), ("families.html", "data-(?:member|joined)")]
    for gender, person in GENDERED.items():
        band = page(family, f"people/{person}.html").split('class="sheet"')[0]
        assert leaf(band) == gender, person
        assert says(gender, hidden(band)), person
        for name, attribute in lists:
            html = page(family, name)
            row = re.search(rf'<li\b[^>]*{attribute}="{person}".*?</li>', html, flags=re.S)
            assert row is not None, (name, person)
            assert leaf(row.group(0)) == gender, (name, person)
            assert says(gender, hidden(row.group(0))), (name, person)


def test_the_leaves_are_told_apart_without_colour(family: Path) -> None:
    """SC 1.4.1: a man's leaf has one line round it, a woman's two, a dashed one for not
    recorded."""
    css = stylesheet(family)
    assert re.search(r"\.leaf\{[^}]*border:[\d.]+px solid", css)
    assert re.search(r"\.woman\{[^}]*border:\d+px double", css)
    assert re.search(r"\.none\{[^}]*border-style:dashed", css)
    assert not re.search(r"\.man\{[^}]*border", css)


@pytest.mark.parametrize(
    "name",
    [
        "family-tree.html",
        "family-tree/all.html",
        "people/p10.html",
        "people.html",
        "families.html",
    ],
)
def test_the_key_names_the_three(family: Path, name: str) -> None:
    """Each word has a small leaf of its kind beside it: colour and shape."""
    legend = element(page(family, name), "data-legend", "gender")
    assert text(legend) == "Man Woman Not recorded"
    assert re.findall(r'class="leaf ([a-z]+)"', legend) == ["man", "woman", "none"]


# The reviewer's fixes of 2026-11-30 (the second addendum of the 2026-11-30 decision record)

TREE_PAGES = ["family-tree.html", "family-tree/all.html"]
THIS_YEAR = datetime.now(
    UTC
).year  # the build's year; a run across New Year's midnight may fail once


def all_family_pages(family: Path) -> list[str]:
    names = [*TREE_PAGES, "people.html", "families.html"]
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
    for name in all_family_pages(family)[4:]:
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
    main = element(html, "data-place", "born-in")
    attached = element(html, "data-place", "joined")
    assert f'data-person="{born_in}"' in opening(main)
    assert f'data-person="{joined}"' in opening(attached)
    # On the line both have a row; anywhere else the partner is one line under the other.
    joins = "with Example" if 'class="with"' in opening(attached) else "Joined the family"
    assert joins in text(attached)
    if source:
        assert f"from {source}" in text(attached)
    assert "Joined the family" not in text(main)


def test_in_a_partners_own_family_they_are_born_in(family: Path) -> None:
    """Pine joined the Alder family and was born into the Willow family, under his card."""
    html = page(family, "family-tree/all.html")
    willow = element(html, "data-family-branch", "willow")
    assert 'data-person="p33"' in opening(element(couple(willow, "p33"), "data-place", "born-in"))
    assert 'data-person="p34"' in opening(element(couple(willow, "p33"), "data-place", "joined"))
    pine = element(willow, "data-person", "p13")
    assert 'data-place="born-in"' in opening(pine)


def test_a_person_page_marks_the_partner_joined(family: Path) -> None:
    garnet = element(page(family, "people/p04.html"), "data-section", "partner")
    assert "Joined the family" in text(element(garnet, "data-person", "p05"))
    hazel = page(family, "people/p05.html")
    garnet = element(element(hazel, "data-section", "partner"), "data-person", "p04")
    assert "Joined the family" not in text(garnet)
    assert "joined Example Alder's family" in text(hazel.split('class="sheet"')[0])


def test_the_list_by_family_puts_each_partner_under_the_person_they_joined(family: Path) -> None:
    html = page(family, "families.html")
    alder = element(html, "data-family", "alder")
    order = re.findall(r'data-(member|joined)="([^"]+)"', alder)
    assert order[order.index(("member", "p04")) + 1] == ("joined", "p05")
    assert text(element(alder, "data-joined", "p05")).endswith("partner")
    assert not {"p05", "p09", "a02"} & {person for kind, person in order if kind == "member"}
    hawthorn = element(html, "data-family", "hawthorn")
    assert 'data-member="p05"' in hawthorn  # born into her own family


def test_counts_say_known_unless_the_list_is_complete(family: Path) -> None:
    html = page(family, "family-tree.html")
    alder = element(html, "id", "alder")
    counts = [
        text(c) for c in re.findall(r"<span[^>]*data-count[^>]*>.*?</span>", alder, flags=re.S)
    ]
    # Alder's list is complete; Cedar's is not.
    assert counts[:2] == ["2 children", "7 known children"]
    poppy = text(element(element(html, "data-branch", "p30"), "data-slot", "branch-summary"))
    assert "1 child" in poppy  # Poppy's list is complete
    assert "known" not in poppy


def test_a_person_page_counts_children_the_same_way(family: Path) -> None:
    alder = page(family, "people/a01.html")
    assert text(element(alder, "id", "children")) == "Their children 2"
    ivy = page(family, "people/p10.html")
    assert text(element(ivy, "id", "children")) == "Their children 2 known"
    assert numbers(ivy)["known children"] == "2"


def test_birth_years_show_the_actual_and_official_year_and_the_age(family: Path) -> None:
    html = page(family, "family-tree/all.html")
    quince = text(cards(html, "p14")[0])
    assert f"Born 1993, officially 1994, turns {THIS_YEAR - 1993} this year" in quince
    assert f"Born 1968, turns {THIS_YEAR - 1968} this year" in text(cards(html, "p03")[0])
    assert "turns" not in text(cards(html, "a06")[0])  # the deceased
    assert "turns" not in text(cards(html, "a03")[0])  # an estimate


def test_the_page_for_an_unknown_account_names_the_creator(family: Path) -> None:
    words = text(page(family, "auth/not-allowed.html"))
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


def test_someone_without_a_partner_has_no_partner_section(family: Path) -> None:
    html = page(family, "people/p17.html")  # Tansy, no partner
    assert 'data-section="partner"' not in html
    assert text(element(page(family, "people/p12.html"), "id", "partner")) == "Partner"


def test_brothers_and_sisters_are_left_out_when_there_are_none(family: Path) -> None:
    html = page(family, "people/p51.html")  # Wisteria, an only child
    assert 'data-section="siblings"' not in html
    assert "Brothers and sisters" not in text(html)


def test_brothers_and_sisters_say_known_unless_the_parents_list_is_complete(family: Path) -> None:
    ivy = page(family, "people/p10.html")
    assert text(element(ivy, "id", "siblings")) == "Brothers and sisters 6 known"
    cedar = page(family, "people/a03.html")
    assert text(element(cedar, "id", "siblings")) == "Brothers and sisters 1"
    assert numbers(cedar)["brother or sister"] == "1"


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
    river = {"place-bank", "river"}  # the public home page's own names for two drawings
    for name in [p.relative_to(family).as_posix() for p in family.rglob("*.html")]:
        html = page(family, name)
        css = "".join((family / sheet).read_text(encoding="utf-8") for sheet in stylesheets(html))
        defined = defined_classes(css) | river
        used = {
            c for value in re.findall(r'class="([^"]*)"', html) for c in unescape(value).split()
        }
        assert sorted(used - defined) == [], name


def stylesheet(family: Path) -> str:
    """The one stylesheet that every page of the family site loads."""
    sheets = {
        sheet
        for path in family.rglob("*.html")
        for sheet in stylesheets(path.read_text(encoding="utf-8"))
    }
    assert len(sheets) == 1, sheets
    return (family / sheets.pop()).read_text(encoding="utf-8")


def test_every_public_page_links_only_the_sites_own_stylesheet(public: Path) -> None:
    """Importing a family component would put its stylesheet on a public page even unshown, so
    public mode reaches family code only through "@home" and "@page". File names carry a hash of
    their content, so the test compares each page with the home page's, never with a family
    build's."""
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


def test_the_switch_is_in_the_header_and_on_phones_in_the_menu(family: Path) -> None:
    """One is shown at a time: the header keeps one row on a phone, with no compact switch."""
    html = page(family, "family-tree.html")
    places = re.findall(r'action="/prefs/theme"[^>]*data-place="([a-z]+)"', html)
    assert sorted(places) == ["header", "menu"]


def test_a_public_page_has_no_switch(public: Path) -> None:
    for p in public.rglob("*.html"):
        assert "/prefs/theme" not in p.read_text(encoding="utf-8"), p.name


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
    by_family = page(family, "families.html")
    for person, entry in tamil_names().items():
        name = both(entry)
        assert cards(trees[1], person), person
        for tree_page in trees:
            assert [c for c in cards(tree_page, person) if not name.search(c)] == [], person
        assert name.search(heading(page(family, f"people/{person}.html"))), person
        chips = [
            c for attr in ("data-member", "data-joined") for c in elements(by_family, attr, person)
        ]
        assert chips, person
        assert [c for c in chips if not name.search(c)] == [], person
        assert name.search(element(people, "data-entry", person)), person
    # The home preview shows the first family's second and third generations: a03 has a Tamil name.
    preview = element(page(family, "index.html"), "id", "family")
    assert both(everyone()["a03"]).search(preview)


def test_a_person_without_a_tamil_name_shows_no_empty_element(family: Path) -> None:
    tree_all = page(family, "family-tree/all.html")
    assert cards(tree_all, NO_TAMIL)
    assert [c for c in cards(tree_all, NO_TAMIL) if 'lang="ta"' in c] == []
    assert 'lang="ta"' not in heading(page(family, f"people/{NO_TAMIL}.html"))
    assert [a for a in links(page(family, "people.html"), NO_TAMIL) if 'lang="ta"' in a] == []
    preview = element(page(family, "index.html"), "id", "family")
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


def size(css: str, token: str) -> tuple[float, float]:
    """A type token's smallest and largest size, in rem."""
    found = re.search(rf"--type-{token}:\s*clamp\(([\d.]+)rem,[^,]+,\s*([\d.]+)rem\)", css)
    assert found is not None, token
    return float(found.group(1)), float(found.group(2))


def test_a_name_is_larger_than_the_tamil_under_it_and_a_partners_smaller() -> None:
    """Names large and the Tamil small under them (the owner, 2026-12-06), at every width."""
    css = (ROOT / "site" / "src" / "family" / "family.css").read_text(encoding="utf-8")
    for selector, token in ((".name-link", "person"), (".name-link .ta", "meta")):
        rule = re.search(rf"^{re.escape(selector)} \{{(.*?)^\}}", css, flags=re.S | re.M)
        assert rule is not None, selector
        assert f"var(--type-{token})" in rule.group(1), selector
    person, partner, tamil = (size(css, t) for t in ("person", "partner", "meta"))
    for i in (0, 1):
        assert person[i] > partner[i] > tamil[i]


# The river design (docs/decisions/2026-12-31-the-river-design-of-the-family-site.md)


def parents() -> dict[str, list[str]]:
    """Each child's recorded parents, by the names a heading may say: a former partner without
    consent is left out, and an unnamed one is "partner"."""
    found: dict[str, list[str]] = {}

    def walk(entry: Entry) -> None:
        partner = entry.get("partner")
        shown = [entry["en"]]
        if partner and not (partner.get("former") and not partner.get("consent")):
            named = partner.get("en") and not partner.get("unnamed")
            shown.append(partner["en"] if named else "partner")
        for child in entry.get("children", []):
            found.setdefault(child["id"], shown)
            walk(child)
        if partner:
            walk({"en": "", **partner})

    for family in tree():
        walk(family["root"])
    return found


def test_a_heading_names_the_recorded_parents_of_the_children_under_it(family: Path) -> None:
    html = page(family, "family-tree/all.html")
    recorded = parents()
    seen = 0
    for m in re.finditer(r"<(h[3-6])[^>]*>Children of (.*?)</\1>", html):
        named = text(m.group(2)).split(" and ")
        inside = element(html[html.index("<ol", m.end()) :], "role", "list")
        children: list[str] = []
        depth = 0  # of lists: a branch inside this one has its own heading
        for tag in re.finditer(
            r'<ol\b|</ol>|<li class="child.*?data-person="([^"]+)"', inside, re.S
        ):
            if tag.group(1) is None:
                depth += -1 if tag.group(0) == "</ol>" else 1
            elif depth == 1:
                children.append(tag.group(1))
        assert children, named
        for child in children:
            assert sorted(recorded[child]) == sorted(named), child
        seen += len(children)
    assert seen > 30


def test_see_in_the_tree_leads_to_the_persons_own_card(family: Path) -> None:
    """In the family they were born into; beside their partner for someone born into none."""
    html = page(family, "family-tree/all.html")
    for person in everyone():
        link = re.search(
            r'<a href="/family-tree/all#([^"]+)"[^>]*>See in the tree</a>',
            page(family, f"people/{person}.html"),
        )
        if link is None:  # nested too deep for the tree
            assert not cards(html, person), person
            continue
        assert html.count(f'id="{link.group(1)}"') == 1, person
        landed = opening(element(html, "id", link.group(1)))
        assert f'data-person="{person}"' in landed, person
        born_in = [c for c in cards(html, person) if 'data-place="born-in"' in opening(c)]
        assert ('data-place="born-in"' in landed) == bool(born_in), person
    hazel = element(element(html, "id", "hawthorn"), "id", "person-p05")
    assert "Example Hazel" in text(hazel)
