"""scripts/check-photo-metadata.py, run as the hook runs it, on clean images and planted copies.

The fixtures are 8x8 images made with ffmpeg and stripped with the command in CONTRIBUTING.md.
Each test copies them into its throwaway folder and plants tags there with exiftool, so no
committed file ever holds metadata. Every refusal is also checked for the rule that the check
names the tag but never prints its value.
"""

import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "scripts" / "check-photo-metadata.py"
FIXTURES = ROOT / "tests" / "fixtures" / "photos"
VALUE = "Plantedvalue417"
# The command CONTRIBUTING.md gives for stripping a photo, as exiftool arguments.
STRIP = ("-all=", "-tagsFromFile", "@", "-Orientation", "-overwrite_original")
type Run = Callable[..., subprocess.CompletedProcess[str]]


def copy(throwaway: Path, kind: str, name: str = "photo") -> Path:
    target = throwaway / f"{name}.{kind}"
    shutil.copyfile(FIXTURES / f"clean.{kind}", target)
    return target


def plant(run: Run, image: Path, *tags: str) -> None:
    result = run("exiftool", "-q", "-overwrite_original", *tags, image)
    assert result.returncode == 0, result.stderr


def check(run: Run, *images: Path) -> tuple[int, str]:
    result = run(CHECK, *images)
    output = result.stdout + result.stderr
    assert VALUE.casefold() not in output.casefold(), "the check printed a tag's value"
    return result.returncode, output


@pytest.mark.parametrize("kind", ["jpg", "png", "webp"])
def test_a_stripped_image_passes(throwaway: Path, run: Run, kind: str) -> None:
    assert check(run, copy(throwaway, kind)) == (
        0,
        "1 image(s) hold no metadata beyond their pixels and orientation\n",
    )


def test_the_committed_images_pass(run: Run) -> None:
    """git names them: the folder also holds the pictures of a build that runs beside this test."""
    kinds = [f":(icase)*.{kind}" for kind in ("jpg", "png", "webp")]
    listed = run("git", "-C", ROOT, "ls-files", "-z", "--", *kinds)
    assert listed.returncode == 0, listed.stderr
    images = [ROOT / name for name in listed.stdout.split("\0") if name]
    assert images, "no image found"
    assert check(run, *images)[0] == 0


@pytest.mark.parametrize(
    ("kind", "tag", "reported"),
    [
        ("jpg", f"-GPSLatitude={VALUE[-3:]}", "GPS:GPSLatitude"),
        ("jpg", f"-Make={VALUE}", "IFD0:Make"),
        ("jpg", f"-SerialNumber={VALUE}", "ExifIFD:SerialNumber"),
        ("jpg", f"-IPTC:City={VALUE}", "IPTC:City"),
        ("jpg", f"-XMP:Creator={VALUE}", "XMP-dc:Creator"),
        ("jpg", f"-Comment={VALUE}", "File:Comment"),
        ("png", f"-PNG:Software={VALUE}", "PNG:Software"),
        ("png", f"-XMP:Creator={VALUE}", "XMP-dc:Creator"),
        ("png", f"-Make={VALUE}", "PNG:Make"),  # exiftool writes it as a text chunk
        ("webp", f"-XMP:Creator={VALUE}", "XMP-dc:Creator"),
        ("webp", f"-Make={VALUE}", "IFD0:Make"),
    ],
)
def test_a_planted_tag_is_refused_by_name(
    throwaway: Path, run: Run, kind: str, tag: str, reported: str
) -> None:
    image = copy(throwaway, kind)
    plant(run, image, tag)
    code, output = check(run, image)
    assert (code, f"photo.{kind}: {reported}" in output) == (1, True)


@pytest.mark.parametrize("kind", ["jpg", "png", "webp"])
def test_data_after_the_end_of_the_image_is_refused(throwaway: Path, run: Run, kind: str) -> None:
    image = copy(throwaway, kind)
    with image.open("ab") as handle:
        handle.write(VALUE.encode())
    code, output = check(run, image)
    assert (code, "data after the end of the image" in output) == (1, True)


@pytest.mark.parametrize("kind", ["jpg", "png", "webp"])
def test_a_cut_image_is_refused(throwaway: Path, run: Run, kind: str) -> None:
    image = copy(throwaway, kind)
    image.write_bytes(image.read_bytes()[:-4])
    assert check(run, image)[0] == 1


@pytest.mark.parametrize("name", ["photo.heic", "photo.gif", "photo.tiff"])
def test_another_format_is_refused(throwaway: Path, run: Run, name: str) -> None:
    image = throwaway / name
    shutil.copyfile(FIXTURES / "clean.png", image)
    code, output = check(run, image)
    assert (code, "add photos as JPEG, PNG or WebP" in output) == (1, True)


def test_a_file_that_is_not_an_image_is_refused(throwaway: Path, run: Run) -> None:
    image = throwaway / "photo.jpg"
    image.write_text("not an image\n")
    code, output = check(run, image)
    assert (code, "not a JPEG, PNG or WebP file" in output) == (1, True)


@pytest.mark.parametrize("kind", ["jpg", "png", "webp"])
def test_the_documented_command_strips_a_photo_and_keeps_its_orientation(
    throwaway: Path, run: Run, kind: str
) -> None:
    image = copy(throwaway, kind)
    plant(run, image, f"-GPSLatitude={VALUE[-3:]}", f"-Make={VALUE}", f"-XMP:Creator={VALUE}")
    plant(run, image, "-Orientation#=6")
    assert check(run, image)[0] == 1
    assert run("exiftool", "-q", *STRIP, image).returncode == 0
    assert check(run, image)[0] == 0
    orientation = run("exiftool", "-s3", "-n", "-Orientation", image)
    assert orientation.stdout.strip() == "6"


def test_contributing_gives_the_tested_command() -> None:
    assert f"exiftool {' '.join(STRIP)} <photo>" in (ROOT / "CONTRIBUTING.md").read_text()


def test_the_hook_runs_in_ci() -> None:
    config = (ROOT / ".pre-commit-config.yaml").read_text()
    block = config.split("      - id: photo-metadata\n", 1)[1].split("\n      - ", 1)[0]
    assert "stages:" not in block, "the hook must keep the default stages, manual (CI) included"
