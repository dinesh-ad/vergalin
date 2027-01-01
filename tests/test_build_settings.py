"""The build settings SITE_MODE and TREE_DATA, on a made-up tree in tests/fixtures/tree/.

These build the site with Astro and take seconds each, so they are marked "build": CI's Site job
runs them with pytest -m build, and the default run leaves them out. In public mode a living
person stays a private card whatever the tree file holds. In family mode names and birth years
show, an "unnamed" person stays private, a former partner shows only with consent, and every page
is noindex, and the family build adds the five sign-in pages under auth/, a "Family" label and a
Sign out link (docs/decisions/2026-11-29-family-sign-in-pages.md).
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterator
from html import unescape
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "tree" / "family-tree.json"
# The creator's name shows in both modes, as the public data allows; these only in family mode.
LIVING = ["Example Alpha", "Example Beta", "Example Gamma", "Example Delta"]
LIVING += ["Example Epsilon", "Example Zeta", "Example Former", "Example Eta", "Example Theta"]
NEVER = ["Example Hidden", "Example Secret"]
NOINDEX = '<meta name="robots" content="noindex, nofollow">'
CHECK = ROOT / "scripts" / "check-built-site.py"
# The sign-in pages, each with its heading; their apostrophes are typographic.
APOSTROPHE = "\N{RIGHT SINGLE QUOTATION MARK}"
AUTH = {
    "auth/sign-in.html": "Welcome home.",
    "auth/not-allowed.html": f"This Google account isn{APOSTROPHE}t on the family list",
    "auth/sign-in-failed.html": f"Signing in didn{APOSTROPHE}t finish",
    "auth/sign-out.html": "Sign out of the family site?",
    "auth/signed-out.html": f"You{APOSTROPHE}re signed out",
}
SIGN_OUT_LINK = 'href="/auth/sign-out"'
LABEL = ">Family</span>"
pytestmark = pytest.mark.build


@pytest.fixture
def out() -> Iterator[Path]:
    """A fresh build folder under site/.astro, which git ignores. Astro moves files into it with a
    rename, so it must be on the site's file system, which the system temp folder may not be."""
    folder = Path(tempfile.mkdtemp(prefix="test-build-", dir=ROOT / "site" / ".astro"))
    yield folder / "dist"
    shutil.rmtree(folder)


def build(out: Path, **settings: str) -> subprocess.CompletedProcess[str]:
    corepack = shutil.which("corepack")
    assert corepack is not None, "the build tests need Node's corepack on PATH"
    env = os.environ | {"ASTRO_TELEMETRY_DISABLED": "1"} | settings
    return subprocess.run(
        [corepack, "pnpm", "exec", "astro", "build", "--outDir", str(out)],
        cwd=ROOT / "site",
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )


def pages(out: Path) -> dict[str, str]:
    return {str(p.relative_to(out)): p.read_text(encoding="utf-8") for p in out.rglob("*.html")}


def built_once(mode: str) -> Iterator[Path]:
    """The made-up tree built once in the mode, shared by the module's tests of that mode."""
    folder = Path(tempfile.mkdtemp(prefix=f"test-build-{mode}-", dir=ROOT / "site" / ".astro"))
    done = build(folder / "dist", TREE_DATA=str(FIXTURE), SITE_MODE=mode)
    assert done.returncode == 0, done.stdout + done.stderr
    yield folder / "dist"
    shutil.rmtree(folder)


@pytest.fixture(scope="module")
def public() -> Iterator[Path]:
    yield from built_once("public")


@pytest.fixture(scope="module")
def family() -> Iterator[Path]:
    yield from built_once("family")


def site_check(out: Path) -> tuple[int, str]:
    done = subprocess.run(
        [sys.executable, "-B", str(CHECK), str(out)],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    return done.returncode, done.stdout + done.stderr


FAMILY_SITE = "https://family.vergalin.com/family-tree"
REDIRECTS = [
    f"/family-tree {FAMILY_SITE} 301",
    f"/ta/family-tree {FAMILY_SITE} 301",
    "/ta / 301",
    "/ta/privacy /privacy 301",
]


def tree_words() -> set[str]:
    """Every family title and every person's English and Tamil name in the made-up tree."""
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    found: set[str] = set()

    def walk(entry: object) -> None:
        if isinstance(entry, list):
            for item in entry:
                walk(item)
        elif isinstance(entry, dict):
            found.update(entry[k] for k in ("en", "ta", "title") if isinstance(entry.get(k), str))
            for key in ("root", "partner", "children"):
                walk(entry.get(key))

    walk(data["families"])
    return found


def selectors(css: str) -> list[str]:
    """The selector part of every rule: the text before each "{" since the last "{", "}" or ";"."""
    return [m.group(1) for m in re.finditer(r"([^{};]*)\{", css)]


def test_the_public_site_shows_no_family(public: Path) -> None:
    """The public site is for anyone: no tree page, no person, no family, anywhere it ships."""
    for gone in ("family-tree.html", "family-tree", "people", "people.html", "auth"):
        assert not (public / gone).exists(), gone
    words = tree_words()
    assert "Example Creator" in words
    shipped = {
        p.relative_to(public).as_posix(): p.read_bytes().decode("utf-8")
        for p in sorted(public.rglob("*"))
        if p.is_file() and p.suffix in {".html", ".css", ""}
    }
    assert {"_redirects", "_headers", "index.html"} <= set(shipped)
    assert any(name.endswith(".css") for name in shipped)
    for name, text in shipped.items():
        assert [w for w in words if w in text] == [], name
        for box in ("Example", "Living, kept private", "partner", "Name unknown", "data-sign"):
            assert box not in text, (name, box)
        if name.endswith(".css"):
            assert [s for s in selectors(text) if re.search(r"#[A-Za-z]", s)] == [], name
    words_ = "Sign in to see the family tree"
    assert re.search(rf'<a href="{FAMILY_SITE}"[^<]*>\s*{words_}\s*</a>', shipped["index.html"])
    lines = [x for x in shipped["_redirects"].splitlines() if x and not x.startswith("#")]
    assert lines == REDIRECTS


def test_public_mode_shows_no_living_name_or_year(public: Path) -> None:
    for name, page in pages(public).items():
        assert not [n for n in LIVING + NEVER if n in page], name
        assert "Born " not in page, name
        assert NOINDEX not in page, name
        assert "former partner" not in page.lower(), name


def description(page: str) -> str:
    found = re.search(r'<meta name="description" content="([^"]*)"', page)
    assert found is not None
    return unescape(found.group(1))


def test_the_home_descriptions_say_genealogy(public: Path) -> None:
    """The home keeps the Vergalin Backup clause, which Google's verification reads, unchanged."""
    home = description(pages(public)["index.html"])
    assert "its genealogy and family tree" in home
    assert home.endswith(", and the home of Vergalin Backup.")


# No page names anyone by a role word, in either language: whole words, any case.
ROLES = re.compile(
    r"\b(?:husband|wife|son|daughter|keeper)s?\b|keeps this tree|கணவர்|கணவன்|மனைவி|மகன்|மகள்", re.I
)


def test_no_page_in_either_mode_holds_a_role_word(public: Path, family: Path) -> None:
    for build_ in (public, family):
        html = pages(build_)
        assert len(html) >= 3
        for name, page in html.items():
            assert ROLES.findall(page) == [], name


def test_an_unnamed_partner_reads_by_the_person_they_joined(family: Path) -> None:
    """Family mode only: the public site shows no tree."""
    tree = unescape(pages(family)["family-tree.html"])
    assert "Example Elder's partner" in tree
    assert "Name unknown" not in tree
    assert "Example Theta's partner" in tree


def test_the_home_preview_tells_gender_by_hidden_words(
    family: Path,
) -> None:
    """Family mode's home only: the public home has no preview."""
    html = pages(family)
    for name, man, woman in (("index.html", "man", "woman"),):
        for word in (man, woman):
            assert len(re.findall(rf'class="unseen">{word}<', html[name])) == 2, name


def test_the_couple_sign_is_an_infinity_sign(public: Path, family: Path) -> None:
    """Family mode only: decoration beside a couple, an image named once in the key."""
    for build_ in (family,):
        tree = pages(build_)["family-tree.html"]
        assert "locked hearts" not in tree
        assert "interlocking rings" not in tree
        assert tree.count('aria-label="Infinity sign"') == 1
        assert re.search(
            r'aria-label="Infinity sign"[^>]*>.*?</svg>\s*Partners</li>', tree, re.DOTALL
        )
        signs = re.findall(r'<svg[^>]*data-sign="infinity".*?</svg>', tree, re.DOTALL)
        assert len(signs) > 1
        for sign in signs:
            assert 'viewBox="0 0 24 24"' in sign
            assert 'stroke="currentColor"' in sign
            assert sign.count("<path") == 1
    assert 'data-sign="ended"' not in "".join(pages(public).values())


def test_a_former_partner_gets_the_sign_with_a_break(family: Path) -> None:
    """Only the couple that ended carries the broken sign, and the key names it once."""
    tree = pages(family)["family-tree.html"]
    couples = re.findall(r'<ul [^>]*aria-label="Couple".*?</ul>', tree, re.DOTALL)
    ended = [c for c in couples if 'data-sign="ended"' in c]
    assert len(ended) == 1
    assert "Example Former" in ended[0]
    assert all("Example Former" not in c for c in couples if c not in ended)
    assert tree.count('aria-label="Infinity sign with a break"') == 1
    assert re.search(
        r'aria-label="Infinity sign with a break"[^>]*>.*?</svg>\s*Former partners</li>',
        tree,
        re.DOTALL,
    )


def test_family_mode_shows_names_and_marks_every_page_noindex(family: Path) -> None:
    html = pages(family)
    tree = html["family-tree.html"]
    assert [n for n in [*LIVING, "Example Creator"] if n not in tree] == []
    assert "Born 1990" in tree
    assert tree.count("former partner ") == 1
    assert "Living family are shown only as private cards." not in tree
    assert 'Years marked "about" are estimates.' in tree
    for name, page in html.items():
        assert not [n for n in NEVER if n in page], name
        assert NOINDEX in page, name


def test_public_mode_has_no_sign_in_page_label_sign_out_or_form(public: Path) -> None:
    assert not (public / "auth").exists()
    assert not list(public.rglob("google-mark*")), "the Google mark is a family mode file"
    for name, page in pages(public).items():
        assert [w for w in ("Sign out", "/auth/", LABEL, "<form") if w in page] == [], name
    assert site_check(public)[0] == 0


def test_family_mode_has_the_five_sign_in_pages(family: Path) -> None:
    html = pages(family)
    for name, heading in AUTH.items():
        page = html[name]
        assert re.search(rf"<h1[^>]*>{re.escape(heading)}</h1>", page), name
        assert NOINDEX in page, name
        assert [w for w in ("<nav", "site-nav", "<script") if w in page] == [], name
        assert not [n for n in LIVING + NEVER + ["Example"] if n in page], name
    sign_in = html["auth/sign-in.html"]
    assert 'href="/auth/login"' in sign_in
    assert "Continue with Google" in sign_in


def test_the_forms_are_the_sign_out_page_s_and_each_page_s_scheme_switch(family: Path) -> None:
    """Only the sign-out page signs out; every page has the colour scheme switch: once on a
    sign-in page, and in the header and the phone's menu of every other page
    (docs/decisions/2026-12-01-space-glass-and-two-schemes.md)."""
    for name, page in pages(family).items():
        sign_out = re.findall(r'<form[^>]* method="post"[^>]* action="/auth/logout"', page)
        scheme = re.findall(r'<form method="post" action="/prefs/theme"', page)
        assert len(sign_out) == (name == "auth/sign-out.html"), name
        assert len(scheme) == (1 if name.startswith("auth/") else 2), name
        assert page.count("<form") == len(sign_out) + len(scheme), name


def test_family_mode_pages_carry_the_label_and_two_sign_out_links(family: Path) -> None:
    for name, page in pages(family).items():
        if name.startswith("auth/"):
            continue
        assert page.count(SIGN_OUT_LINK) == 2, name
        assert LABEL in page, name


def test_the_family_build_passes_the_built_site_check(family: Path) -> None:
    code, output = site_check(family)
    assert code == 0, output


@pytest.mark.parametrize(
    ("settings", "reason"),
    [({"SITE_MODE": "everyone"}, "SITE_MODE"), ({"TREE_DATA": "/no/such/tree.json"}, "TREE_DATA")],
)
def test_a_wrong_setting_fails_the_build(out: Path, settings: dict[str, str], reason: str) -> None:
    done = build(out, **settings)
    assert done.returncode != 0
    assert reason in done.stdout + done.stderr


def test_only_the_public_privacy_pages_say_the_site_shows_no_family(
    public: Path, family: Path
) -> None:
    """The family site shows the tree, so its privacy pages must not say it shows no family."""
    words = {
        "privacy.html": "It shows no family",
    }
    for name, sentence in words.items():
        assert sentence in pages(public)[name], name
        assert sentence not in pages(family)[name], name


TAMIL = re.compile(r"[஀-௿]")
PLACES = [("Tamil Nadu", "தமிழ்நாடு"), ("Salem district", "சேலம் மாவட்டம்")]
# The SHA-256 of each place name, in English and in Tamil, that the public site must not
# carry: it names only Salem district, Tamil Nadu, but for one line (the test below). Digests,
# so this public file does not name them either; check one with `printf %s <word> | sha256sum`.
UNNAMED_PLACES = frozenset(
    {
        "1328c00426879e6846d714b6bea0067b41e1eef1091248a1cf985362cc24196d",
        "300d8da91fdf63e6a0dee6a4358643c2de87bfeac5774b4af69d35a2fcb8f1cd",
        "c16b0eef85f7a8aeffe4a9ab136d8f34035c7cb148dc49babe7d86148ec02872",
        "3a7d9d955c2b81e18c5731d766b549ea9a3131a9e3c066e81dded2a90ebb46a0",
    }
)
WORD = re.compile(r"[\w஀-௿]+")


def test_neither_build_has_a_tamil_page_or_a_language_switch(public: Path, family: Path) -> None:
    """The site is in English (docs/decisions/2026-12-05-an-english-site-with-tamil-names.md)."""
    for build_ in (public, family):
        assert not (build_ / "ta.html").exists()
        assert not (build_ / "ta").exists()
        for name, page in pages(build_).items():
            assert 'lang="en"' in page[:200], name
            assert 'role="group" aria-label="Language"' not in page, name
            assert re.search(r"<a\b[^>]*>\s*தமிழ்\s*</a>", page) is None, name
            assert 'hreflang="ta"' not in page, name
            assert 'href="/ta' not in page, name


def test_the_old_tamil_addresses_redirect(public: Path, family: Path) -> None:
    for build_ in (public, family):
        lines = (build_ / "_redirects").read_text(encoding="utf-8").splitlines()
        assert "/ta / 301" in lines
        assert "/ta/privacy /privacy 301" in lines


def test_every_tamil_word_is_inside_lang_ta(
    public: Path, tamil_outside: Callable[[str], list[str]]
) -> None:
    """WCAG 3.1.2: a screen reader reads a Tamil name in Tamil; no Tamil in a title or meta."""
    found_tamil = False
    for name, page in pages(public).items():
        assert tamil_outside(page) == [], name
        found_tamil = found_tamil or bool(TAMIL.search(page))
    assert found_tamil, "the names and places are no longer shown in Tamil"


def test_the_public_build_names_only_salem_district(public: Path) -> None:
    """No built file names a place in the district but the district and the Mettur Dam, and one
    place more in one line of the home page, once and nowhere else (docs/invariants.md)."""
    source = (ROOT / "site" / "src" / "content" / "home.ts").read_text(encoding="utf-8")
    allowed = re.search(r'^    peacocks: "([^"]+)",$', source, re.MULTILINE)
    assert allowed is not None
    texts = {}
    for path in sorted(public.rglob("*")):
        if path.is_file():
            try:
                texts[path.relative_to(public).as_posix()] = path.read_bytes().decode("utf-8")
            except UnicodeDecodeError:
                continue
    assert "index.html" in texts
    assert texts["index.html"].count(allowed[1]) == 1
    texts["index.html"] = texts["index.html"].replace(allowed[1], "")
    for name, text in texts.items():
        digests = {hashlib.sha256(w.encode()).hexdigest() for w in WORD.findall(text)}
        assert not digests & UNNAMED_PLACES, name
        assert "Mettur taluk" not in text, name
    home = texts["index.html"]
    assert "roots are in Salem district, Tamil Nadu, where the Mettur Dam" in home


def test_the_place_names_are_in_both_scripts(public: Path) -> None:
    home = pages(public)["index.html"]
    for english, tamil in PLACES:
        assert re.search(rf'{english}\s*·\s*<span lang="ta">{tamil}</span>', home), english
    assert re.search(r'<span lang="ta">வேர்களின்</span>', home)


# The card of a shared link (docs/invariants.md): each tag's attribute, and its value where every
# page has the same one.
CARD = {
    "og:type": "website",
    "og:site_name": "Vergalin",
    "og:title": None,
    "og:description": None,
    "og:url": None,
    "og:locale": "en_GB",
    "og:image": "https://vergalin.com/share.jpg",
    "og:image:type": "image/jpeg",
    "og:image:width": "1200",
    "og:image:height": "630",
    "og:image:alt": "The name Vergalin beside a river, and the Mettur Dam at dawn.",
    "twitter:card": "summary_large_image",
}


def card_tags(page: str) -> list[tuple[str, str]]:
    """Every Open Graph and Twitter tag of a page, in order, repeats included."""
    tags = re.findall(r'<meta (?:property|name)="((?:og|twitter):[^"]*)" content="([^"]*)"', page)
    assert len(tags) == len(re.findall(r'"(?:og|twitter):', page)), "a tag in another form"
    return [(name, unescape(value)) for name, value in tags]


def card_of(page: str, url: str) -> list[tuple[str, str]]:
    """The tags the page must have, with the title and the description it already has."""
    title = re.search(r"<title>([^<]*)</title>", page)
    assert title is not None
    own = {
        "og:title": unescape(title.group(1)),
        "og:description": description(page),
        "og:url": url,
    }
    return sorted((name, own.get(name) or value or "") for name, value in CARD.items())


def jpeg_size(data: bytes) -> tuple[int, int]:
    """A JPEG's width and height, from its frame header."""
    assert data[:2] == b"\xff\xd8", "not a JPEG"
    at = 2
    while data[at + 1] not in (0xC0, 0xC1, 0xC2):
        at += 2 + int.from_bytes(data[at + 2 : at + 4])
    return int.from_bytes(data[at + 7 : at + 9]), int.from_bytes(data[at + 5 : at + 7])


def test_every_public_page_has_one_card_and_its_picture_is_as_the_tags_say(public: Path) -> None:
    html = pages(public)
    with_address = 0
    for name, page in html.items():
        address = re.search(r'<link rel="canonical" href="([^"]*)"', page)
        if address is None:
            assert card_tags(page) == [], name
            continue
        with_address += 1
        assert sorted(card_tags(page)) == card_of(page, address.group(1)), name
    assert with_address == len(html) - 1, "every page but the 404 has a canonical address"
    picture = (public / "share.jpg").read_bytes()
    assert jpeg_size(picture) == (1200, 630)
    assert len(picture) < 300_000


def test_only_the_family_sites_sign_in_page_has_a_card(family: Path) -> None:
    """Every shared link of that site ends there; a card elsewhere could hold a person's name."""
    html = pages(family)
    sign_in = html.pop("auth/sign-in.html")
    address = "https://family.vergalin.com/auth/sign-in"
    assert sorted(card_tags(sign_in)) == card_of(sign_in, address)
    assert [name for name, page in html.items() if card_tags(page)] == []
