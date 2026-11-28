"""The site's four font subsets: pinned, renamed where the licence asks, small and complete.

scripts/make-fonts.py makes them; these tests pin the bytes it made, check that the Lora, Source
Sans 3 and Cinzel subsets present no reserved name (their OFL Reserved Font Names), that each
subset stays small, that the wordmark face holds exactly the capitals of VERGALIN, that every
character the site's source holds is in the font that serves its script, and that the stylesheet
asks for each font only for the characters the script kept.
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
HEADING = "vergalin-heading-3.021-latin.woff2"
TEXT = "vergalin-text-3.052-latin.woff2"
TAMIL = "noto-serif-tamil-v2.004-tamil.woff2"
WORDMARK = "vergalin-wordmark-2.000-caps.woff2"
PINNED = {
    HEADING: "b74b788737d3f243479b8b47c446b7c4cc00b4ccc5b553cfa7bbd970de6fcdd1",
    TEXT: "0727ae8d7e4601af862db0ea77f1b938ad4d719ada79d69bafcb59c9f2bdae5a",
    TAMIL: "d8a72e09840ea7c71109d00cca95a4b8da0d880baf3e7c6231706b115b4ecd56",
    WORDMARK: "c7ddc6ec050ed26be8d6adfc763a3d9462dd5337a57b577a194e1febd1c2b6fd",
    # Each release's licence, copied unchanged: Lora's from its release, Source Sans 3's from its
    # repository at the release tag, Noto Serif Tamil's from its release zip, Cinzel's from its
    # repository at the same commit as the font.
    "lora-3.021-OFL.txt": "1d9a970809ac804b582a6ce7f0ebc4e7fefcbfd7ff6299cad35ee656a21be716",
    "source-sans-3.052-LICENSE.md": (
        "89ad2c4f66dd29127527493e729c31e731f111cf10faf5774c3db9275ed0c22c"
    ),
    "noto-serif-tamil-v2.004-OFL.txt": (
        "f8ff8ce7d0a81bf8d5e121c635ef027250c531f2fd37d5988b8dd6e45f19d7f1"
    ),
    "cinzel-2.000-OFL.txt": "a46624198eeb4c2e442c38b0ff3bd8f52caeefd76675c36f410e2fb69014a239",
}
RENAMED = {
    HEADING: ("Vergalin Heading", "Lora"),
    TEXT: ("Vergalin Text", "Source"),
    WORDMARK: ("Vergalin Wordmark", "Cinzel"),
}
PRESENTED_NAMES = (1, 3, 4, 6, 16, 17, 21, 22, 25)  # the name IDs that present the font's name
LARGEST = 64_000  # bytes for one subset: each page loads at most three
TAMIL_BLOCK = range(0x0B80, 0x0C00)
# Lora has no l with dot below; the site writes it only in body text (vērkaḷin), in Vergalin Text.
NOT_IN_HEADINGS = {"ḷ"}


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


@pytest.mark.parametrize(("name", "names"), RENAMED.items())
def test_a_renamed_face_presents_no_reserved_name(name: str, names: tuple[str, str]) -> None:
    new, reserved = names
    records = TTFont(FONTS / name)["name"].names
    presented = [str(record) for record in records if record.nameID in PRESENTED_NAMES]
    assert presented, "no name record presents the font"
    assert all(reserved not in shown for shown in presented), presented
    assert any(new in shown for shown in presented)


@pytest.mark.parametrize("name", [HEADING, TEXT, TAMIL, WORDMARK])
def test_each_subset_stays_small(name: str) -> None:
    assert (FONTS / name).stat().st_size <= LARGEST


def test_every_character_of_the_site_is_in_its_font() -> None:
    sources = (ROOT / "site" / "src").rglob("*")
    text = "".join(
        p.read_text(encoding="utf-8") for p in sources if p.suffix in {".astro", ".ts", ".json"}
    )
    used = {ord(c) for c in text if c.isprintable() and not c.isspace()}
    tamil = {c for c in used if c in TAMIL_BLOCK}
    assert tamil, "the site's source holds no Tamil"
    assert tamil <= _cmap(TAMIL)
    for latin, allowed in ((HEADING, NOT_IN_HEADINGS), (TEXT, set())):
        missing = sorted(chr(c) for c in used - tamil - _cmap(latin))
        assert set(missing) <= allowed, f"{latin} lacks {missing}"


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


def test_the_tamil_subset_keeps_the_shaping_features() -> None:
    font = TTFont(FONTS / TAMIL)
    # The features Noto Serif Tamil v2.004 itself has for Tamil (it has no haln, unlike the sans).
    for tag, needed in {"GSUB": {"akhn", "psts", "abvs"}, "GPOS": {"abvm", "dist"}}.items():
        table = font[tag]
        assert isinstance(table, BaseTTXConverter)
        kept = {record.FeatureTag for record in table.table.FeatureList.FeatureRecord}
        assert needed <= kept, f"{tag} lost {sorted(needed - kept)}"


def test_the_wordmark_face_holds_exactly_the_capitals_of_vergalin() -> None:
    assert _cmap(WORDMARK) == {ord(c) for c in "VERGALIN"}
