#!/usr/bin/env python3
"""Make the site's four font subsets from their official sources, the same way every time.

Each download, and the source font inside a release zip, is checked against its sha256. The
variable fonts are limited to weights 400 to 700; every font is subset to what it serves with every
OpenType layout feature kept, and written as WOFF2 into site/public/fonts/. Lora, Source Sans 3
and Cinzel have OFL Reserved Font Names, so their subsets are renamed "Vergalin Heading",
"Vergalin Text" and "Vergalin Wordmark". tests/test_site_fonts.py pins the results, and
site/src/styles/global.css asks for each file only for its unicodes.

Usage: make-fonts.py <Lora zip> <Source Sans 3 VF zip> <Noto Serif Tamil zip> <Cinzel-Regular.ttf>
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
# The capitals of the wordmark VERGALIN, the only text set in Cinzel.
WORDMARK: Final = "U+0041,U+0045,U+0047,U+0049,U+004C,U+004E,U+0052,U+0056"
OUT: Final = Path(__file__).resolve().parents[1] / "site/public/fonts"
OPTIONS: Final = ("--layout-features=*", "--name-IDs=*", "--flavor=woff2")


class Font(NamedTuple):
    """One download, the font in it, and how it is cut."""

    zip_sha256: str  # the downloaded file: a release zip, or the font itself when member is None
    member: str | None
    member_sha256: str
    unicodes: str
    output: str
    new_name: str | None  # the family name a Reserved Font Name requires, or None to keep it
    variable: bool = (
        True  # a variable font is cut to weights 400 to 700; a static one is kept whole
    )


FONTS: Final = (
    Font(  # https://github.com/cyrealtype/Lora-Cyrillic/releases/tag/v3.021
        "19061972d1124d258dffd41f3ad12ce2db513f9b31fb98ece7afe7b538e8647f",
        "variable/Lora[wght].ttf",
        "01d46508311124b2f7d7986cf914c5a889f0a1a6644e1a90d469aec648aeaa2e",
        LATIN,
        "vergalin-heading-3.021-latin.woff2",
        "Vergalin Heading",
    ),
    Font(  # https://github.com/adobe-fonts/source-sans/releases/tag/3.052R
        "d8e2ac355e06e6a0f0e0a0b1ac0c2451afa707584d7bb9d6b11ef9e4b749904c",
        "VF/SourceSans3VF-Upright.ttf",
        "1147db9a3f0edd4956068de77930148acce2742dd76d57f7239b2b1c687ac63f",
        LATIN,
        "vergalin-text-3.052-latin.woff2",
        "Vergalin Text",
    ),
    Font(  # https://github.com/notofonts/tamil/releases/tag/NotoSerifTamil-v2.004
        "96b61d2f72b8fd69adc7ef644918cdaab9dd6c83f6440587fe93e6461a0aa82c",
        "NotoSerifTamil/full/slim-variable-ttf/NotoSerifTamil[wght].ttf",
        "c3fe3f5d5c0aab4d5a0b7d1132975226abd76c8c63785eff98e4f9abb9889d44",
        TAMIL,
        "noto-serif-tamil-v2.004-tamil.woff2",
        None,
    ),
    Font(  # https://github.com/NDISCOVER/Cinzel/blob/dd598495b0fb2ad84270d5cc75d642d2f1e8eabf/fonts/ttf/Cinzel-Regular.ttf
        "af0031129f27dc752e8629a80b793d27abea94027faa27cc660c3fc33f607a1f",
        None,
        "af0031129f27dc752e8629a80b793d27abea94027faa27cc660c3fc33f607a1f",
        WORDMARK,
        "vergalin-wordmark-2.000-caps.woff2",
        "Vergalin Wordmark",
        variable=False,
    ),
)


def sha256(data: bytes) -> str:
    """Return the hex sha256 of the bytes."""
    return hashlib.sha256(data).hexdigest()


def rename(font: TTFont, new_name: str) -> None:
    """Give the font the family name new_name in every name record that presents it."""
    table = font["name"]
    style = table.getDebugName(2) or "Regular"
    postscript = new_name.replace(" ", "")
    names = {1: new_name, 3: f"{postscript}-{style}", 4: f"{new_name} {style}", 6: postscript}
    names |= {16: new_name, 21: new_name, 25: postscript}
    for record in list(table.names):
        if record.nameID in names:
            key = (record.platformID, record.platEncID, record.langID)
            table.setName(names[record.nameID], record.nameID, *key)


def make(font: Font, archive: Path) -> Path:
    """Check one download, cut its font and write the WOFF2."""
    data = archive.read_bytes()
    if sha256(data) != font.zip_sha256:
        sys.exit(f"make-fonts: {archive} is not the recorded release")
    if font.member is None:
        source = data
    else:
        with zipfile.ZipFile(archive) as release:  # one named member, never extracted whole
            source = release.read(font.member)
    if sha256(source) != font.member_sha256:
        sys.exit(f"make-fonts: {font.member or archive} is not the recorded source font")
    # Every save keeps the source's own timestamp, so the same inputs give the same bytes.
    cut = TTFont(io.BytesIO(source), recalcTimestamp=False)
    if font.variable:
        cut = instancer.instantiateVariableFont(cut, {"wght": (400, 700)})
    cut.recalcTimestamp = False
    if font.new_name is not None:
        rename(cut, font.new_name)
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
    """Make the four subsets from the four downloads, in FONTS order."""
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
