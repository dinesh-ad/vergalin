"""The new site's three font subsets: pinned, renamed where the licence asks, and complete.

scripts/make-fonts.py makes them; these tests pin the bytes it made, check that the Source Sans 3
subset presents no "Source" name (its OFL Reserved Font Name), that every character the site's
source holds is in the font that serves its script, and that the stylesheet asks for each font only
for the characters the script kept.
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
PINNED = {
    "fraunces-1.000-latin.woff2": (
        "cc92715bc319d1d64dfcd85c3dbd630a3d6f389beafd92f9279c633cabb8642c"
    ),
    "vergalin-text-3.052-latin.woff2": (
        "7ae6c4815db3c949467bc15428733d5f3b1d4ea4601869e4716ec4e349c6cadd"
    ),
    "noto-serif-tamil-v2.004-tamil.woff2": (
        "d8a72e09840ea7c71109d00cca95a4b8da0d880baf3e7c6231706b115b4ecd56"
    ),
    # Each release's licence, copied unchanged: Fraunces and Source Sans 3 from their
    # repositories at the release tag, Noto Serif Tamil from its release zip.
    "fraunces-1.000-OFL.txt": "bdf4c22802eaf804f998195871c6b8938aac2ac14b2d78a8bd66a6f1eced833b",
    "source-sans-3.052-LICENSE.md": (
        "89ad2c4f66dd29127527493e729c31e731f111cf10faf5774c3db9275ed0c22c"
    ),
    "noto-serif-tamil-v2.004-OFL.txt": (
        "f8ff8ce7d0a81bf8d5e121c635ef027250c531f2fd37d5988b8dd6e45f19d7f1"
    ),
}
PRESENTED_NAMES = (1, 3, 4, 6, 16, 17, 21, 22, 25)  # the name IDs that present the font's name
TAMIL_BLOCK = range(0x0B80, 0x0C00)


def _script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("make_fonts", ROOT / "scripts" / "make-fonts.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _cmap(name: str) -> set[int]:
    cmap = TTFont(FONTS / name).getBestCmap()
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


def test_the_text_face_presents_no_reserved_name() -> None:
    names = TTFont(FONTS / "vergalin-text-3.052-latin.woff2")["name"].names
    presented = [str(record) for record in names if record.nameID in PRESENTED_NAMES]
    assert presented, "no name record presents the font"
    assert all("Source" not in name for name in presented), presented
    assert any("Vergalin Text" in name for name in presented)


def test_every_character_of_the_site_is_in_its_font() -> None:
    sources = (ROOT / "site" / "src").rglob("*")
    text = "".join(
        p.read_text(encoding="utf-8") for p in sources if p.suffix in {".astro", ".ts", ".json"}
    )
    used = {ord(c) for c in text if c.isprintable() and not c.isspace()}
    tamil = {c for c in used if c in TAMIL_BLOCK}
    assert tamil, "the site's source holds no Tamil"
    assert tamil <= _cmap("noto-serif-tamil-v2.004-tamil.woff2")
    for latin in ("fraunces-1.000-latin.woff2", "vergalin-text-3.052-latin.woff2"):
        missing = sorted(chr(c) for c in used - tamil - _cmap(latin))
        assert not missing, f"{latin} lacks {missing}"


def test_the_stylesheet_asks_for_each_font_only_for_what_the_script_kept() -> None:
    script = _script()
    css = (ROOT / "site" / "src" / "styles" / "global.css").read_text()
    faces = re.findall(
        r'@font-face \{.*?url\("/fonts/([^"]+)"\).*?unicode-range:([^;]+);', css, re.DOTALL
    )
    wanted = {font.output: font.unicodes.replace(",", " ") for font in script.FONTS}
    assert {name for name, _ in faces} == set(wanted)
    for name, ranges in faces:
        assert _ranges(ranges) == _ranges(wanted[name]), name


def test_fraunces_has_no_wonky_forms() -> None:
    # WONK is pinned to 0, and the upright h, m, n, s and & are in the character map itself, so no
    # renderer can show the leaning forms. The subset keeps glyph names so this can be read.
    font = TTFont(FONTS / "fraunces-1.000-latin.woff2")
    assert {axis.axisTag for axis in font["fvar"].axes} == {"opsz", "wght"}
    cmap = font.getBestCmap()
    assert cmap is not None
    shown = {char: cmap[ord(char)] for char in "hmns&"}
    assert shown == {"h": "h.alt", "m": "m.alt", "n": "n.alt", "s": "s.alt", "&": "ampersand.alt"}


def test_the_tamil_subset_keeps_the_shaping_features() -> None:
    font = TTFont(FONTS / "noto-serif-tamil-v2.004-tamil.woff2")
    # The features Noto Serif Tamil v2.004 itself has for Tamil (it has no haln, unlike the sans).
    for tag, needed in {"GSUB": {"akhn", "psts", "abvs"}, "GPOS": {"abvm", "dist"}}.items():
        table = font[tag]
        assert isinstance(table, BaseTTXConverter)
        kept = {record.FeatureTag for record in table.table.FeatureList.FeatureRecord}
        assert needed <= kept, f"{tag} lost {sorted(needed - kept)}"
