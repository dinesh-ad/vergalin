#!/usr/bin/env python3
"""Make the new site's three font subsets from their official releases, the same way every time.

Each release zip and the source font inside it are checked against their sha256. The variable
fonts are limited to weights 400 to 700 (Fraunces also to SOFT 0 and WONK 0), subset to the
script each one serves with every OpenType layout feature kept, and written as WOFF2 into
site/public/fonts/. Source Sans 3 reserves the name "Source" for unmodified versions (its OFL
Reserved Font Name), so its subset is renamed "Vergalin Text". tests/test_site_fonts.py pins the
results, and site/src/styles/global.css asks for each file only for its UNICODES.

Usage: make-fonts.py <Fraunces zip> <Source Sans 3 VF zip> <Noto Serif Tamil zip>
(the download commands are in CONTRIBUTING.md)
"""

import hashlib
import io
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Final, NamedTuple

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

# Basic Latin and Latin-1, typographic punctuation, and the e with macron and the l with dot below
# that a Tamil word's transliteration needs (vērkaḷin).
LATIN: Final = (
    "U+0000-00FF,U+0113,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+1E37,U+2000-206F,"
    "U+20AC,U+2122,U+2212"
)
TAMIL: Final = "U+0B80-0BFF,U+200C-200D"
OUT: Final = Path(__file__).resolve().parents[1] / "site/public/fonts"
NEW_NAME: Final = "Vergalin Text"
OPTIONS: Final = ("--layout-features=*", "--name-IDs=*", "--glyph-names", "--flavor=woff2")


class Font(NamedTuple):
    """One release, the font in it, and how it is cut."""

    zip_sha256: str
    member: str
    member_sha256: str
    limits: dict[str, float | tuple[float, float]]
    unicodes: str
    output: str
    rename: bool


FONTS: Final = (
    Font(  # https://github.com/undercasetype/Fraunces/releases/tag/1.000
        "8d8b81dfaeb89433f5c908e1d8d0a4b202bd627bd80d4cd5ff56f311fdcad19f",
        "UnderCaseType_Fraunces_1.000/Fonts - Desktop/Fraunces[SOFT,WONK,opsz,wght].ttf",
        "7464bf3306f218e5e494ad830b18ecdcfb405868addcd7f7128d0d024f8589d1",
        {"SOFT": 0, "WONK": 0, "wght": (400, 700)},
        LATIN,
        "fraunces-1.000-latin.woff2",
        rename=False,
    ),
    Font(  # https://github.com/adobe-fonts/source-sans/releases/tag/3.052R
        "d8e2ac355e06e6a0f0e0a0b1ac0c2451afa707584d7bb9d6b11ef9e4b749904c",
        "VF/SourceSans3VF-Upright.ttf",
        "1147db9a3f0edd4956068de77930148acce2742dd76d57f7239b2b1c687ac63f",
        {"wght": (400, 700)},
        LATIN,
        "vergalin-text-3.052-latin.woff2",
        rename=True,
    ),
    Font(  # https://github.com/notofonts/tamil/releases/tag/NotoSerifTamil-v2.004
        "96b61d2f72b8fd69adc7ef644918cdaab9dd6c83f6440587fe93e6461a0aa82c",
        "NotoSerifTamil/full/slim-variable-ttf/NotoSerifTamil[wght].ttf",
        "c3fe3f5d5c0aab4d5a0b7d1132975226abd76c8c63785eff98e4f9abb9889d44",
        {"wght": (400, 700)},
        TAMIL,
        "noto-serif-tamil-v2.004-tamil.woff2",
        rename=False,
    ),
)


def sha256(data: bytes) -> str:
    """Return the hex sha256 of the bytes."""
    return hashlib.sha256(data).hexdigest()


def rename(font: TTFont) -> None:
    """Give the font the family name NEW_NAME in every name record that presents it."""
    table = font["name"]
    style = table.getDebugName(2) or "Regular"
    postscript = NEW_NAME.replace(" ", "")
    names = {1: NEW_NAME, 3: f"{postscript}-{style}", 4: f"{NEW_NAME} {style}", 6: postscript}
    names |= {16: NEW_NAME, 21: NEW_NAME, 25: postscript}
    for record in list(table.names):
        if record.nameID in names:
            key = (record.platformID, record.platEncID, record.langID)
            table.setName(names[record.nameID], record.nameID, *key)


def apply_fixed_variations(font: TTFont) -> None:
    """Put into the character map every glyph swap that pinning the axes made unconditional.

    Fraunces swaps its leaning h, m, n, s and & for upright ones only when WONK is 0, through a
    feature variation that a renderer applies as rvrn. Once WONK is pinned, that variation has no
    condition left; mapping the characters to the upright glyphs directly makes them the font's own
    forms, whether or not a renderer applies rvrn.
    """
    gsub = font["GSUB"].table if "GSUB" in font else None
    variations = getattr(gsub, "FeatureVariations", None)  # only GSUB 1.1 has the field
    if gsub is None or variations is None:
        return
    records = variations.FeatureVariationRecord
    fixed = [
        record for record in records if not getattr(record.ConditionSet, "ConditionTable", None)
    ]
    swaps: dict[str, str] = {}
    for record in fixed:
        for substitution in record.FeatureTableSubstitution.SubstitutionRecord:
            for index in substitution.Feature.LookupListIndex:
                for table in gsub.LookupList.Lookup[index].SubTable:
                    table = getattr(
                        table, "ExtSubTable", table
                    )  # an extension lookup wraps its table
                    swaps.update(getattr(table, "mapping", None) or {})
    for table in font["cmap"].tables:
        table.cmap = {code: swaps.get(glyph, glyph) for code, glyph in table.cmap.items()}
    variations.FeatureVariationRecord = [r for r in records if r not in fixed]
    variations.FeatureVariationCount = len(variations.FeatureVariationRecord)


def make(font: Font, archive: Path) -> Path:
    """Check one release, cut its font and write the WOFF2."""
    data = archive.read_bytes()
    if sha256(data) != font.zip_sha256:
        sys.exit(f"make-fonts: {archive} is not the recorded release")
    with zipfile.ZipFile(archive) as release:  # one named member, never extracted whole
        source = release.read(font.member)
    if sha256(source) != font.member_sha256:
        sys.exit(f"make-fonts: {font.member} is not the recorded source font")
    # Every save keeps the release's own timestamp, so the same inputs give the same bytes.
    cut = instancer.instantiateVariableFont(
        TTFont(io.BytesIO(source), recalcTimestamp=False), font.limits
    )
    cut.recalcTimestamp = False
    apply_fixed_variations(cut)
    if font.rename:
        rename(cut)
    target = OUT / font.output
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        staged = Path(work) / "cut.ttf"
        cut.save(staged)
        subset.main(
            [str(staged), f"--unicodes={font.unicodes}", *OPTIONS, f"--output-file={target}"]
        )
    return target


def main(argv: list[str]) -> int:
    """Make the three subsets from the three release zips, in FONTS order."""
    if len(argv) != len(FONTS):
        print(__doc__, file=sys.stderr)
        return 2
    for font, archive in zip(FONTS, argv, strict=True):
        target = make(font, Path(archive))
        size = target.stat().st_size
        print(f"{target.name}: {size} bytes, sha256 {sha256(target.read_bytes())}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
