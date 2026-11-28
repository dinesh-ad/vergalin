#!/usr/bin/env python3
"""Refuse an image that carries metadata: a location, a camera, an author, a comment or any text.

exiftool reads every tag of the given files, unknown ones included (-a -u -G1). A JPEG, PNG or
WebP passes only when each of its tags is in ALLOWED, which holds what describes the pixels
(format, size, colour encoding) and the EXIF orientation, and when nothing follows the end of the
image, which exiftool does not report for a JPEG. Any other image format is refused: photos are
added as JPEG, PNG or WebP. Tag values are never printed, since they are what must not be
published. CONTRIBUTING.md gives the exiftool command that strips a photo.

Usage: check-photo-metadata.py <image>...
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Final, NoReturn

EXIFTOOL_TIMEOUT: Final = 120  # seconds for one exiftool run (standard 4.4)
ACCEPTED: Final = frozenset({".jpg", ".jpeg", ".png", ".webp"})
# Every tag an image may keep, as exiftool -G1 names it. A tag is added here only after it is seen
# on a stripped image and shown to describe the pixels, never the person, place or camera.
ALLOWED: Final = frozenset(
    {
        "SourceFile",
        "ExifTool:ExifToolVersion",
        "Composite:ImageSize",
        "Composite:Megapixels",
        "File:FileType",
        "File:FileTypeExtension",
        "File:MIMEType",
        "File:ImageWidth",
        "File:ImageHeight",
        "File:EncodingProcess",
        "File:BitsPerSample",
        "File:ColorComponents",
        "File:YCbCrSubSampling",
        "JFIF:JFIFVersion",
        "JFIF:ResolutionUnit",
        "JFIF:XResolution",
        "JFIF:YResolution",
        "PNG:ImageWidth",
        "PNG:ImageHeight",
        "PNG:BitDepth",
        "PNG:ColorType",
        "PNG:Compression",
        "PNG:Filter",
        "PNG:Interlace",
        "PNG-pHYs:PixelUnits",
        "PNG-pHYs:PixelsPerUnitX",
        "PNG-pHYs:PixelsPerUnitY",
        "RIFF:ImageWidth",
        "RIFF:ImageHeight",
        "RIFF:HorizontalScale",
        "RIFF:VerticalScale",
        "RIFF:VP8Version",
        "RIFF:WebP_Flags",
        # The stripping command keeps the orientation, so a photo is not shown on its side.
        "File:ExifByteOrder",  # the byte order of the EXIF block that holds the orientation
        "IFD0:Orientation",
        "IFD0:YCbCrPositioning",
    }
)
# The file system's own facts (name, size, dates, permissions), not the image's.
ALLOWED_GROUPS: Final = frozenset({"System"})


def fail(message: str) -> NoReturn:
    """Print the reason and exit 1."""
    print(f"photo-metadata: {message}", file=sys.stderr)
    sys.exit(1)


def png_end(data: bytes) -> int | None:
    """Return the offset just after the IEND chunk, or None when the chunks do not parse."""
    pos = 8
    while pos + 8 <= len(data):
        length = int.from_bytes(data[pos : pos + 4], "big")
        kind = data[pos + 4 : pos + 8]
        pos += 12 + length
        if kind == b"IEND":
            return pos if pos <= len(data) else None
    return None


def jpeg_end(data: bytes) -> int | None:
    """Return the offset just after the EOI marker that ends the image, or None."""
    pos = 2
    while pos + 1 < len(data):
        if data[pos] != 0xFF:
            return None
        marker = data[pos + 1]
        if marker == 0xFF:  # a fill byte before a marker
            pos += 1
            continue
        pos += 2
        if marker == 0xD9:
            return pos
        if 0xD0 <= marker <= 0xD7 or marker == 0x01:  # markers without a length
            continue
        if pos + 2 > len(data):
            return None
        length = int.from_bytes(data[pos : pos + 2], "big")
        if length < 2:
            return None
        pos += length
        if marker == 0xDA:  # entropy-coded data runs to the next marker
            while True:
                pos = data.find(b"\xff", pos)
                if pos < 0 or pos + 1 >= len(data):
                    return None
                following = data[pos + 1]
                if following == 0x00 or 0xD0 <= following <= 0xD7:
                    pos += 2  # a stuffed byte or a restart marker, still image data
                    continue
                break
    return None


def webp_end(data: bytes) -> int | None:
    """Return the end of the RIFF container that its header declares."""
    return 8 + int.from_bytes(data[4:8], "little") if len(data) >= 12 else None


def end_problem(path: Path) -> str | None:
    """Say why the file is not one whole JPEG, PNG or WebP with nothing after it, or None."""
    data = path.read_bytes()
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        end = png_end(data)
    elif data.startswith(b"\xff\xd8"):
        end = jpeg_end(data)
    elif data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        end = webp_end(data)
    else:
        return "not a JPEG, PNG or WebP file"
    if end is None:
        return "the image does not parse"
    if end != len(data):
        return "data after the end of the image" if end < len(data) else "the image is cut short"
    return None


def read_tags(paths: list[Path]) -> list[dict[str, object]]:
    """Return the tags exiftool reads from each file, in the order given."""
    exiftool = shutil.which("exiftool")
    if exiftool is None:
        fail("exiftool is not on PATH (CONTRIBUTING.md)")
    names = [str(p) if p.is_absolute() else f"./{p}" for p in paths]  # never read as an option
    result = subprocess.run(  # noqa: S603  # exiftool from shutil.which, no shell, fixed options
        [exiftool, "-j", "-a", "-u", "-G1", *names],
        capture_output=True,
        check=False,
        timeout=EXIFTOOL_TIMEOUT,
    )
    if result.returncode:
        # exiftool's own message is not printed: it can quote what the file holds.
        fail(f"exiftool could not read every file (exit code {result.returncode})")
    tags: list[dict[str, object]] = json.loads(result.stdout)
    if len(tags) != len(paths):
        fail("exiftool did not report on every file")
    return tags


def problems(paths: list[Path]) -> list[str]:
    """Return one line per refused tag or file, naming the tag but never its value."""
    found = []
    readable = []
    for path in paths:
        if path.suffix.lower() not in ACCEPTED:
            found.append(f"{path}: add photos as JPEG, PNG or WebP")
        elif (problem := end_problem(path)) is not None:
            found.append(f"{path}: {problem}")
        else:
            readable.append(path)
    if readable:
        for path, tags in zip(readable, read_tags(readable), strict=True):
            found += [
                f"{path}: {tag}"
                for tag in sorted(tags)
                if tag not in ALLOWED and tag.split(":", 1)[0] not in ALLOWED_GROUPS
            ]
    return found


def main(argv: list[str]) -> int:
    """Check the given images."""
    if not argv:
        fail("usage: check-photo-metadata.py <image>...")
    found = problems([Path(arg) for arg in argv])
    for line in found:
        print(line, file=sys.stderr)
    if found:
        fail(f"{len(found)} problem(s); strip the photo as CONTRIBUTING.md says, then check again")
    print(f"{len(argv)} image(s) hold no metadata beyond their pixels and orientation")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
