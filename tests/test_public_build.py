"""The public build, byte for byte: every file the default build writes, and its sha256.

The public site must not change when only family mode changes. This test builds the default
site (public mode, this repository's own tree) and compares the whole file list and every
file's hash with tests/fixtures/public-build.sha256, made from main's build. A file added,
missing or changed fails, by name. A deliberate change to the public site regenerates the
manifest in the same pull request, so the change shows in review:

    uv run --locked python -B tests/test_public_build.py --write

The build takes seconds, so the test is marked "build", like tests/test_build_settings.py.
"""

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "tests" / "fixtures" / "public-build.sha256"
SETTINGS = ("SITE_MODE", "TREE_DATA")  # the default build has neither

pytestmark = pytest.mark.build


def build(out: Path) -> None:
    corepack = shutil.which("corepack")
    assert corepack is not None, "the build tests need Node's corepack on PATH"
    env = {k: v for k, v in os.environ.items() if k not in SETTINGS}
    env["ASTRO_TELEMETRY_DISABLED"] = "1"
    done = subprocess.run(
        [corepack, "pnpm", "exec", "astro", "build", "--outDir", str(out)],
        cwd=ROOT / "site",
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr


def hashes(out: Path) -> dict[str, str]:
    """Every built file's path, with forward slashes, and its sha256."""
    return {
        p.relative_to(out).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(out.rglob("*"))
        if p.is_file()
    }


def manifest_text(files: dict[str, str]) -> str:
    return "".join(f"{digest}  {path}\n" for path, digest in sorted(files.items()))


def read_manifest() -> dict[str, str]:
    files = {}
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        digest, path = line.split("  ", 1)
        files[path] = digest
    return files


def built() -> Iterator[Path]:
    """The default site built into a fresh folder under site/.astro, which git ignores."""
    folder = Path(tempfile.mkdtemp(prefix="test-public-build-", dir=ROOT / "site" / ".astro"))
    try:
        build(folder / "dist")
        yield folder / "dist"
    finally:
        shutil.rmtree(folder)


@pytest.fixture(scope="module")
def public() -> Iterator[Path]:
    yield from built()


def test_the_public_build_is_byte_for_byte_the_manifests(public: Path) -> None:
    want, got = read_manifest(), hashes(public)
    added = sorted(set(got) - set(want))
    missing = sorted(set(want) - set(got))
    changed = sorted(path for path in set(want) & set(got) if want[path] != got[path])
    assert (added, missing, changed) == ([], [], []), (
        f"the public build changed: added {added}, missing {missing}, changed {changed}. "
        "If the public site was meant to change, regenerate the manifest (see the docstring)."
    )


def test_the_manifest_is_sorted_and_names_each_file_once() -> None:
    lines = MANIFEST.read_text(encoding="utf-8").splitlines()
    paths = [line.split("  ", 1)[1] for line in lines]
    assert paths == sorted(set(paths))
    assert all(len(line.split("  ", 1)[0]) == 64 for line in lines)


if __name__ == "__main__" and sys.argv[1:] == ["--write"]:
    for out in built():
        MANIFEST.write_text(manifest_text(hashes(out)), encoding="utf-8")
        sys.stdout.write(f"{MANIFEST.relative_to(ROOT)}: {len(hashes(out))} files\n")
