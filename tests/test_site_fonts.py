"""The font subsets of both sites: pinned, small and complete.

scripts/make-fonts.py makes them; these tests pin the bytes it made, check that each subset stays
small, that every character the site's source holds is in the font that serves its script, and that
each stylesheet asks for each font only for the characters the script kept. The fonts of both sites
are in site/src/river/public/fonts/; the family site's own, which holds every letter of people's
Tamil names, in site/public/fonts/. None reserves its name.
"""

import hashlib
import importlib.util
import re
from pathlib import Path
from types import ModuleType

import pytest
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.otBase import BaseTTXConverter

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "site" / "public" / "fonts"
TAMIL = "noto-serif-tamil-v2.004-tamil.woff2"
PINNED = {
    TAMIL: "d8a72e09840ea7c71109d00cca95a4b8da0d880baf3e7c6231706b115b4ecd56",
    # The release's licence, copied unchanged from its zip.
    "noto-serif-tamil-v2.004-OFL.txt": (
        "f8ff8ce7d0a81bf8d5e121c635ef027250c531f2fd37d5988b8dd6e45f19d7f1"
    ),
}
RIVER = ROOT / "site" / "src" / "river" / "public" / "fonts"
ARIMA = "arima-1.100-500-latin.woff2"
MUKTA = "mukta-malar-2.538-400-latin-tamil.woff2"
MUKTA_MEDIUM = "mukta-malar-2.538-500-latin.woff2"
MUKTA_BOLD = "mukta-malar-2.538-600-latin.woff2"
TIRO = "tiro-tamil-1.65-name.woff2"
RIVER_PINNED = {
    ARIMA: "2cf25ff7c89d8891cdfbacf9334842ab1bd8c81d94d1cbd886a1fbfd4d2877ad",
    MUKTA: "cb0c0a7c9b5aa4a8840e6ddc2230a816b2614022e4d5434b4b15a9447658b429",
    MUKTA_MEDIUM: "5214cd6acaf606e5e6800a804f44d6caaf01ec9d369e0831e52f7ac38dfe67d6",
    MUKTA_BOLD: "e1fb919e6ba0849741305abe78c0dba3902c714366af0c3893259cef08d5f867",
    TIRO: "9e620583e8bbb31dd310d673b9ab86f97d3d22c8996452cd34fb43a6e783bc3d",
    # Each licence, copied unchanged from the same release or commit as its font.
    "arima-1.100-OFL.txt": "aae6749568fe746a578b16cb6ca8ca9a22729b0c738254e17c21b23a61972bd0",
    "mukta-malar-2.538-OFL.txt": (
        "4886c5f226b62151aacc70abe27c3ec80cfa59cce6e77cabc4a53bc9aedd838e"
    ),
    "tiro-tamil-1.65-OFL.txt": "2ed6051706542c5d6d96480318152b17900bb6d4dbadb11d7d5d6464d8b3e0dd",
}
LARGEST = 64_000  # bytes for one subset
TAMIL_BLOCK = range(0x0B80, 0x0C00)


def _script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("make_fonts", ROOT / "scripts" / "make-fonts.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _cmap(name: str, folder: Path = FONTS) -> set[int]:
    cmap = TTFont(folder / name).getBestCmap()
    assert cmap is not None, f"{name} has no Unicode cmap"
    return set(cmap)


def _ranges(text: str) -> set[int]:
    points: set[int] = set()
    for part in re.split(r"[\s,]+", text.strip()):
        low, _, high = part.removeprefix("U+").partition("-")
        points |= set(range(int(low, 16), int(high or low, 16) + 1))
    return points


@pytest.mark.parametrize(("name", "sha256"), PINNED.items())
def test_each_file_is_the_pinned_one(name: str, sha256: str) -> None:
    assert hashlib.sha256((FONTS / name).read_bytes()).hexdigest() == sha256


@pytest.mark.parametrize(("name", "sha256"), RIVER_PINNED.items())
def test_each_file_of_the_public_site_is_the_pinned_one(name: str, sha256: str) -> None:
    assert hashlib.sha256((RIVER / name).read_bytes()).hexdigest() == sha256


def test_no_font_file_is_unpinned() -> None:
    assert {p.name for p in FONTS.iterdir()} == set(PINNED)
    assert {p.name for p in RIVER.iterdir()} == set(RIVER_PINNED)


@pytest.mark.parametrize("path", [*FONTS.glob("*.woff2"), *RIVER.glob("*.woff2")], ids=str)
def test_each_subset_stays_small(path: Path) -> None:
    assert path.stat().st_size <= LARGEST


def test_every_character_of_both_sites_is_in_their_fonts() -> None:
    """Every font holds the Latin of every word a page can show; the text font its Tamil, and the
    name's font the name. People's names come from the tree file: the family site's own font holds
    every Tamil letter."""
    sources = [p for p in (ROOT / "site" / "src").rglob("*") if p.suffix in {".astro", ".ts"}]
    text = "".join(p.read_text(encoding="utf-8") for p in sources)
    used = {ord(c) for c in text if c.isprintable() and not c.isspace()}
    tamil = {c for c in used if c in TAMIL_BLOCK}
    assert tamil, "the site's source holds no Tamil"
    assert tamil <= _cmap(MUKTA, RIVER)
    assert tamil <= _cmap(TAMIL)
    for latin in (ARIMA, MUKTA, MUKTA_MEDIUM, MUKTA_BOLD):
        assert sorted(chr(c) for c in used - tamil - _cmap(latin, RIVER)) == [], latin
    name = re.search(r'nameText: \{[^}]*?name: "([^"]+)"', text)
    assert name is not None
    assert {ord(c) for c in name[1]} <= _cmap(TIRO, RIVER)


@pytest.mark.parametrize(
    ("stylesheet", "folder"), [("family/family.css", FONTS), ("river/river.css", RIVER)]
)
def test_a_stylesheet_asks_for_each_font_only_for_what_the_script_kept(
    stylesheet: str, folder: Path
) -> None:
    script = _script()
    css = (ROOT / "site" / "src" / stylesheet).read_text(encoding="utf-8")
    faces = re.findall(
        r'@font-face \{.*?url\("/fonts/([^"]+)"\).*?unicode-range:([^;]+);', css, re.DOTALL
    )
    wanted = {
        font.output: font.unicodes.replace(",", " ")
        for font in script.FONTS
        if font.folder == folder
    }
    assert {name for name, _ in faces} == set(wanted)
    for name, ranges in faces:
        assert _ranges(ranges) == _ranges(wanted[name]), name


def test_the_public_sites_tamil_keeps_the_shaping_features_of_its_fonts() -> None:
    """What Mukta Malar and Tiro Tamil themselves have for the letters kept, and Mukta Malar's
    figures as high as its capitals ("tnum"), which river.css asks for."""
    needed = {MUKTA: {"psts", "haln", "tnum"}, TIRO: {"pres", "psts"}}
    for name, features in needed.items():
        table = TTFont(RIVER / name)["GSUB"]
        assert isinstance(table, BaseTTXConverter)
        kept = {record.FeatureTag for record in table.table.FeatureList.FeatureRecord}
        assert features <= kept, f"{name} lost {sorted(features - kept)}"


def test_the_tamil_subset_keeps_the_shaping_features() -> None:
    font = TTFont(FONTS / TAMIL)
    # The features Noto Serif Tamil v2.004 itself has for Tamil (it has no haln, unlike the sans).
    for tag, needed in {"GSUB": {"akhn", "psts", "abvs"}, "GPOS": {"abvm", "dist"}}.items():
        table = font[tag]
        assert isinstance(table, BaseTTXConverter)
        kept = {record.FeatureTag for record in table.table.FeatureList.FeatureRecord}
        assert needed <= kept, f"{tag} lost {sorted(needed - kept)}"
