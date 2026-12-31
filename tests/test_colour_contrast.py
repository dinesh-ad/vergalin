"""Every colour pair the site shows, scored from the stylesheets' tokens, in both schemes.

Each colour is written once as light-dark(light, dark), in the family site's
site/src/styles/global.css (docs/decisions/2026-12-01-space-glass-and-two-schemes.md) and in the
public site's site/src/river/river.css (docs/decisions/2026-12-31-the-river-design.md). This test
reads those values, resolves var() and light-dark(), and computes the WCAG contrast ratio of each
pair below in the light and in the dark scheme: text needs 4.5:1 (WCAG 2.2 SC 1.4.3), and a ring,
an edge that carries meaning or a focus ring needs 3:1 (SC 1.4.11). A translucent colour (the
glass, the light button) is laid over each ground it floats on, and the pair is scored against the
result. Rendered pages are still measured in Chrome for the decision record; this test keeps the
tokens honest between those checks.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CSS = ROOT / "site" / "src" / "styles" / "global.css"
RIVER = ROOT / "site" / "src" / "river" / "river.css"
SCHEMES = ("light", "dark")

type Rgba = tuple[float, float, float, float]

# Text: 4.5:1. Each pair is (words, ground) by token name; a list of grounds means each of them.
PAGE = ["sandalwood", "card", "sand"]
GLASS = [f"glass-bottom@{ground}" for ground in ("sandalwood", "sand", "forest", "hero-top")]
TEXT: list[tuple[str, str | list[str]]] = [
    # The page and paper.
    ("ink", PAGE),
    ("muted", PAGE),
    ("meta", ["card", "sand"]),
    ("lead", PAGE),
    ("temple", PAGE),
    ("kaveri", PAGE),
    ("tree-tag", PAGE),
    ("creator-ink", ["card", "tag-fill"]),
    # Chips and tags.
    ("tree-tag", ["tag-fill", "tag-soft"]),
    ("kaveri", ["man"]),
    ("temple", ["woman"]),
    # "You" on the viewer's own card: paper on ink (the chip in site/src/family/You.astro).
    ("card", ["ink"]),
    # Red fills: the buttons, the current language, the creator's badge.
    ("on-red", ["red", "red-end", "red-hover", "btn-red-top", "btn-red-bottom"]),
    # The teal "Open the full tree" button.
    ("on-teal", ["kaveri"]),
    # The hero: eyebrow, title and paragraph on its light.
    ("kaveri", ["hero-top", "hero-bottom"]),
    ("ink", ["hero-top", "hero-bottom"]),
    # The family home page's welcome line links to the viewer's page.
    ("temple", ["hero-top", "hero-bottom"]),
    ("lead", ["hero-top", "hero-bottom"]),
    # The light button's words on its translucent fill, over the hero.
    ("kaveri", ["btn-light-bottom@hero-top", "btn-light-bottom@hero-bottom"]),
    # The "Our name" band: heading, text, eyebrow, wordmark and tagline on the logo's green.
    ("band-text", ["forest", "forest-lift", "forest-deep"]),
    ("straw", ["forest", "forest-lift", "forest-deep"]),
    ("wordmark", ["forest", "forest-lift", "forest-deep"]),
    ("gold", ["forest", "forest-lift", "forest-deep"]),
    # The header's labels and the place tag, on the glass's thinner end over each ground below it.
    ("ink", GLASS),
    ("lead", GLASS),
]

# Rings, edges that carry meaning, and the focus ring: 3:1.
NON_TEXT: list[tuple[str, str | list[str]]] = [
    ("kaveri", ["card", "sand"]),
    ("temple", ["card", "sand"]),
    ("unrecorded", ["card", "sand"]),
    # The switch's chosen option, its thumb's ring. The tree's gold is decoration, never a sign.
    ("tree-tag", ["card", "glass-bottom@sandalwood", "glass-bottom@hero-top"]),
    ("ring", [*PAGE, "hero-top", "hero-bottom"]),
]

# The public site: the page, the soft bank under the district, and the dark bank.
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


def theme(css: str) -> dict[str, str]:
    """The --color-* declarations of the first @theme or :root block that has any, by name."""
    block = re.search(r"(?:@theme[^{]*|:root )\{([^}]*--color-.*?)\n\}", css, re.S)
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
def tokens() -> dict[str, str]:
    return theme(CSS.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def river() -> dict[str, str]:
    return theme(RIVER.read_text(encoding="utf-8"))


def test_every_colour_is_written_once_for_both_schemes(tokens: dict[str, str]) -> None:
    """Each token reads in both schemes; the page follows the device unless the switch fixes it."""
    for name in tokens:
        if name == "*":
            continue
        for scheme in SCHEMES:
            colour(name, scheme, tokens)
    css = CSS.read_text(encoding="utf-8")
    assert re.search(r":root \{\s*color-scheme: light dark;", css)
    assert re.search(r':root\[data-scheme="light"\] \{\s*color-scheme: light;', css)
    assert re.search(r':root\[data-scheme="dark"\] \{\s*color-scheme: dark;', css)


@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize(("words", "ground"), pairs(TEXT))
def test_text_keeps_aa(tokens: dict[str, str], scheme: str, words: str, ground: str) -> None:
    got = ratio(colour(words, scheme, tokens), colour(ground, scheme, tokens))
    assert got >= 4.5, f"{words} on {ground} in {scheme}: {got:.2f}"


@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize(("mark", "ground"), pairs(NON_TEXT))
def test_rings_and_focus_keep_three_to_one(
    tokens: dict[str, str], scheme: str, mark: str, ground: str
) -> None:
    got = ratio(colour(mark, scheme, tokens), colour(ground, scheme, tokens))
    assert got >= 3, f"{mark} on {ground} in {scheme}: {got:.2f}"


@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize(("words", "ground"), pairs(RIVER_TEXT))
def test_the_public_sites_text_keeps_aa(
    river: dict[str, str], scheme: str, words: str, ground: str
) -> None:
    got = ratio(colour(words, scheme, river), colour(ground, scheme, river))
    assert got >= 4.5, f"{words} on {ground} in {scheme}: {got:.2f}"


@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize(("mark", "ground"), pairs(RIVER_NON_TEXT))
def test_the_public_sites_focus_keeps_three_to_one(
    river: dict[str, str], scheme: str, mark: str, ground: str
) -> None:
    got = ratio(colour(mark, scheme, river), colour(ground, scheme, river))
    assert got >= 3, f"{mark} on {ground} in {scheme}: {got:.2f}"


def test_a_low_pair_fails() -> None:
    """The check itself: a pale grey on paper is refused."""
    tokens = {"pale": "light-dark(#bbbbbb, #444444)", "paper": "light-dark(#ffffff, #222222)"}
    assert ratio(colour("pale", "light", tokens), colour("paper", "light", tokens)) < 4.5
    assert ratio(colour("pale", "dark", tokens), colour("paper", "dark", tokens)) < 4.5
