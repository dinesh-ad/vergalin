#!/usr/bin/env python3
"""Make the site's font subsets from their official sources, the same way every time.

Each download, and the source font inside a release zip, is checked against its sha256. The
variable fonts are limited to weights 400 to 700; every font is subset to what it serves with every
OpenType layout feature kept, and written as WOFF2 into the folder of the look that uses it: the
family site's site/public/fonts/, or the public site's site/src/river/public/fonts/. Lora, Source
Sans 3 and Cinzel have OFL Reserved Font Names, so their subsets are renamed "Vergalin Heading",
"Vergalin Text" and "Vergalin Wordmark"; Arima, Mukta Malar and Tiro Tamil reserve none and keep
theirs. tests/test_site_fonts.py pins the results, and each look's stylesheet asks for each file
only for its unicodes.

Usage: make-fonts.py <Lora zip> <Source Sans 3 VF zip> <Noto Serif Tamil zip> <Cinzel-Regular.ttf>
                     <Arima-Medium.ttf> <Mukta zip> <Indigo zip>
(FONTS below names each download)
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
# The letters of வேர்களின், the only word set in Tiro Tamil.
TAMIL_NAME: Final = "U+0B95,U+0BA9,U+0BB0,U+0BB3,U+0BB5,U+0BBF,U+0BC7,U+0BCD"
# The letters of the Tamil words the public site sets in its text font; tests/test_site_fonts.py
# finds one that is missing.
TAMIL_WORDS: Final = (
    "U+0B95,U+0B9A,U+0B9F,U+0BA4,U+0BA8,U+0BA9,U+0BAE,U+0BB0,U+0BB2,U+0BB3,U+0BB4,U+0BB5,"
    "U+0BBE,U+0BBF,U+0BC1,U+0BC7,U+0BCD"
)
SITE: Final = Path(__file__).resolve().parents[1] / "site"
FAMILY: Final = SITE / "public/fonts"
RIVER: Final = SITE / "src/river/public/fonts"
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
    folder: Path = FAMILY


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
    Font(  # https://github.com/NDISCOVER/Arima-Font/blob/c5fd72960f129076fbf3759d6d777cedcbceb468/fonts/static/ttf/Arima-Medium.ttf
        "3a87612bbd171255c013873ceff8ac5094cc3cebb45cc14e2030729f5c61325d",
        None,
        "3a87612bbd171255c013873ceff8ac5094cc3cebb45cc14e2030729f5c61325d",
        LATIN,
        "arima-1.100-500-latin.woff2",
        None,
        variable=False,
        folder=RIVER,
    ),
    Font(  # https://github.com/EkType/Mukta/releases/tag/2.539
        "9744cea78aac3229e9139fed92b615d58d69da41b616c63c0301e42583ccc3c4",
        "MuktaMalar-Tamil/MuktaMalar-Regular.ttf",
        "d18463d35d4bfe3fe80cd7a7cb10999fede367c69a440d0555b71c90645555e9",
        f"{LATIN},{TAMIL_WORDS}",
        "mukta-malar-2.538-400-latin-tamil.woff2",
        None,
        variable=False,
        folder=RIVER,
    ),
    Font(  # https://github.com/EkType/Mukta/releases/tag/2.539
        "9744cea78aac3229e9139fed92b615d58d69da41b616c63c0301e42583ccc3c4",
        "MuktaMalar-Tamil/MuktaMalar-Medium.ttf",
        "c93c0fd14bc05adb7454b0d2b10d85ba297dfb876623865198f5d458534edc43",
        LATIN,
        "mukta-malar-2.538-500-latin.woff2",
        None,
        variable=False,
        folder=RIVER,
    ),
    Font(  # https://github.com/EkType/Mukta/releases/tag/2.539
        "9744cea78aac3229e9139fed92b615d58d69da41b616c63c0301e42583ccc3c4",
        "MuktaMalar-Tamil/MuktaMalar-SemiBold.ttf",
        "f7cb03b23edd11ab767af3bf917d5b3facf2048188985910babc7f147db18cd1",
        LATIN,
        "mukta-malar-2.538-600-latin.woff2",
        None,
        variable=False,
        folder=RIVER,
    ),
    Font(  # https://github.com/TiroTypeworks/Indigo/releases/tag/v1.65
        "1420bb50a1ae8efdd133c75577b01b5876439c717e50861036e055e15c17e5f9",
        "fonts/TiroTamil/TTF/TiroTamil-Regular.ttf",
        "7353004b75a32efea0bf10b5eefc9d4adc4916116b1994e33417e8c911335828",
        TAMIL_NAME,
        "tiro-tamil-1.65-name.woff2",
        None,
        variable=False,
        folder=RIVER,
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
    target = font.folder / font.output
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        staged = Path(work) / "cut.ttf"
        cut.save(staged)
        subset.main(
            [str(staged), f"--unicodes={font.unicodes}", *OPTIONS, f"--output-file={target}"]
        )
    return target


def main(argv: list[str]) -> int:
    """Make every subset from the downloads, given in the order FONTS first names each."""
    downloads = list(dict.fromkeys(font.zip_sha256 for font in FONTS))
    if len(argv) != len(downloads):
        print(__doc__, file=sys.stderr)
        return 2
    given = dict(zip(downloads, argv, strict=True))
    for font in FONTS:
        target = make(font, Path(given[font.zip_sha256]))
        size = target.stat().st_size
        print(f"{target.name}: {size} bytes, sha256 {sha256(target.read_bytes())}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
