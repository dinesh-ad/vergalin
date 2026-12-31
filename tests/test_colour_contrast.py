"""Every colour pair the sites show, scored from the stylesheets' tokens, in both schemes.

Each colour is written once as light-dark(light, dark): the shared ones in site/src/river/river.css
(docs/decisions/2026-12-31-the-river-design.md), the family site's own in
site/src/family/family.css (docs/decisions/2026-12-31-the-river-design-of-the-family-site.md). This
test reads those values, resolves light-dark(), and computes the WCAG contrast ratio of each pair
below in the light and in the dark scheme: text needs 4.5:1 (WCAG 2.2 SC 1.4.3), and a line or an
edge that carries meaning and a focus ring need 3:1 (SC 1.4.11).
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RIVER = ROOT / "site" / "src" / "river" / "river.css"
FAMILY = ROOT / "site" / "src" / "family" / "family.css"
SCHEMES = ("light", "dark")

type Rgba = tuple[float, float, float, float]

# Each pair is (words, ground) by token name; a list of grounds means each of them.
# Both sites, text, 4.5:1: the page, the soft bank under the district, and the dark bank.
RIVER_TEXT: list[tuple[str, str | list[str]]] = [
    ("ink", ["page", "soft"]),
    ("text", ["page", "soft"]),
    ("link", ["page", "soft"]),
    ("on-bank", ["bank"]),
    # The menu's Tamil name, and a link of the bank under the pointer.
    ("sand", ["bank"]),
    # The button, and the button under the pointer.
    ("on-sand", ["sand", "on-bank"]),
]
# The focus ring on the page, on the bank, and around a button on the bank; the menu button's sign.
RIVER_NON_TEXT: list[tuple[str, str | list[str]]] = [
    ("ink", ["page", "soft"]),
    ("sand", ["bank"]),
    ("on-bank", ["bank"]),
]

# The family site's rows: on the page, on a card, on the creator's line, and where a link led to.
ROWS = ["page", "card", "line", "here"]
FAMILY_TEXT: list[tuple[str, str | list[str]]] = [
    ("ink", ROWS),
    ("text", ROWS),
    # A leaf's letter, and the chip "You".
    ("man", ROWS),
    ("woman", ROWS),
    ("unrecorded", ROWS),
    ("page", ["ink"]),
]
# A leaf's edge says man, woman or not recorded, on the band's leaf too; the edge of the creator's
# line; the river's streams, which lead to the children; the outline of the row a link led to.
FAMILY_NON_TEXT: list[tuple[str, str | list[str]]] = [
    ("man", ROWS),
    ("woman", ROWS),
    ("unrecorded", ROWS),
    ("line-edge", ["page"]),
    ("flow", ["page"]),
    ("ink", ROWS),
]


def theme(css: str) -> dict[str, str]:
    """The --color-* declarations of the first :root block that has any, by name."""
    block = re.search(r":root \{([^}]*--color-.*?)\n\}", css, re.S)
    assert block, "the stylesheet has no block of colours"
    return dict(re.findall(r"--color-([a-z0-9-]+):\s*([^;]+);", block.group(1)))


def split_args(inner: str) -> list[str]:
    """The top-level comma-separated arguments of a CSS function."""
    out: list[str] = []
    depth, start = 0, 0
    for i, ch in enumerate(inner):
        depth += ch == "("
        depth -= ch == ")"
        if ch == "," and depth == 0:
            out.append(inner[start:i].strip())
            start = i + 1
    out.append(inner[start:].strip())
    return out


def resolve(value: str, scheme: str, tokens: dict[str, str]) -> Rgba:
    """A token's value as red, green, blue (0 to 255) and alpha (0 to 1), in one scheme."""
    value = value.strip()
    if value.startswith("light-dark("):
        light, dark = split_args(value[len("light-dark(") : -1])
        return resolve(light if scheme == "light" else dark, scheme, tokens)
    if m := re.fullmatch(r"var\(--color-([a-z0-9-]+)\)", value):
        return resolve(tokens[m.group(1)], scheme, tokens)
    if m := re.fullmatch(r"#([0-9a-fA-F]{6})", value):
        h = m.group(1)
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 1.0)
    if m := re.fullmatch(r"rgb\((\d+) (\d+) (\d+)(?: / ([\d.]+))?\)", value):
        r, g, b, a = m.groups()
        return (int(r), int(g), int(b), float(a) if a else 1.0)
    raise AssertionError(f"cannot read the colour {value!r}")


def colour(name: str, scheme: str, tokens: dict[str, str]) -> Rgba:
    """A token by name; "top@ground" is the translucent top laid over the ground."""
    if "@" in name:
        top, ground = name.split("@")
        r1, g1, b1, a = colour(top, scheme, tokens)
        r2, g2, b2, _ = colour(ground, scheme, tokens)
        return (r1 * a + r2 * (1 - a), g1 * a + g2 * (1 - a), b1 * a + b2 * (1 - a), 1.0)
    return resolve(tokens[name], scheme, tokens)


def luminance(c: Rgba) -> float:
    def channel(v: float) -> float:
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    return 0.2126 * channel(c[0]) + 0.7152 * channel(c[1]) + 0.0722 * channel(c[2])


def ratio(a: Rgba, b: Rgba) -> float:
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def pairs(table: list[tuple[str, str | list[str]]]) -> list[tuple[str, str]]:
    """Every (words, ground) pair of a table, once each."""
    out = [
        (fg, g)
        for fg, grounds in table
        for g in ([grounds] if isinstance(grounds, str) else grounds)
    ]
    return list(dict.fromkeys(out))


@pytest.fixture(scope="module")
def river() -> dict[str, str]:
    return theme(RIVER.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def family(river: dict[str, str]) -> dict[str, str]:
    """The family site loads both stylesheets."""
    return river | theme(FAMILY.read_text(encoding="utf-8"))


def test_every_colour_is_written_once_for_both_schemes(family: dict[str, str]) -> None:
    """Each token reads in both schemes; the page follows the device unless the switch fixes it."""
    for name in family:
        for scheme in SCHEMES:
            colour(name, scheme, family)
    assert re.search(r":root \{\s*color-scheme: light dark;", RIVER.read_text(encoding="utf-8"))
    css = FAMILY.read_text(encoding="utf-8")
    assert re.search(r':root\[data-scheme="light"\] \{\s*color-scheme: light;', css)
    assert re.search(r':root\[data-scheme="dark"\] \{\s*color-scheme: dark;', css)


@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize(("words", "ground"), pairs(RIVER_TEXT))
def test_text_keeps_aa(river: dict[str, str], scheme: str, words: str, ground: str) -> None:
    got = ratio(colour(words, scheme, river), colour(ground, scheme, river))
    assert got >= 4.5, f"{words} on {ground} in {scheme}: {got:.2f}"


@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize(("mark", "ground"), pairs(RIVER_NON_TEXT))
def test_lines_and_focus_keep_three_to_one(
    river: dict[str, str], scheme: str, mark: str, ground: str
) -> None:
    got = ratio(colour(mark, scheme, river), colour(ground, scheme, river))
    assert got >= 3, f"{mark} on {ground} in {scheme}: {got:.2f}"


@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize(("words", "ground"), pairs(FAMILY_TEXT))
def test_the_family_sites_text_keeps_aa(
    family: dict[str, str], scheme: str, words: str, ground: str
) -> None:
    got = ratio(colour(words, scheme, family), colour(ground, scheme, family))
    assert got >= 4.5, f"{words} on {ground} in {scheme}: {got:.2f}"


@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize(("mark", "ground"), pairs(FAMILY_NON_TEXT))
def test_the_family_sites_lines_keep_three_to_one(
    family: dict[str, str], scheme: str, mark: str, ground: str
) -> None:
    got = ratio(colour(mark, scheme, family), colour(ground, scheme, family))
    assert got >= 3, f"{mark} on {ground} in {scheme}: {got:.2f}"


def test_a_low_pair_fails() -> None:
    """The check itself: a pale grey on paper is refused."""
    tokens = {"pale": "light-dark(#bbbbbb, #444444)", "paper": "light-dark(#ffffff, #222222)"}
    assert ratio(colour("pale", "light", tokens), colour("paper", "light", tokens)) < 4.5
    assert ratio(colour("pale", "dark", tokens), colour("paper", "dark", tokens)) < 4.5
