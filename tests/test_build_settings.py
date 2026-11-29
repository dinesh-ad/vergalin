"""The build settings SITE_MODE and TREE_DATA, on a made-up tree in tests/fixtures/tree/.

These build the site with Astro and take seconds each, so they are marked "build": CI's Site job
runs them with pytest -m build, and the default run leaves them out. In public mode a living
person stays a private card whatever the tree file holds. In family mode names and birth years
show, an "unnamed" person stays private, a former partner shows only with consent, and every page
is noindex.
"""

import os
import shutil
import subprocess
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "tree" / "family-tree.json"
# The keeper's name shows in both modes, as the public data allows; these show only in family mode.
LIVING = ["Example Alpha", "Example Beta", "Example Gamma", "Example Delta"]
LIVING += ["Example Epsilon", "Example Zeta", "Example Former", "Example Eta"]
NEVER = ["Example Hidden", "Example Secret"]
NOINDEX = '<meta name="robots" content="noindex, nofollow">'
pytestmark = pytest.mark.build


@pytest.fixture
def out() -> Iterator[Path]:
    """A fresh build folder under site/.astro, which git ignores. Astro moves files into it with a
    rename, so it must be on the site's file system, which the system temp folder may not be."""
    folder = Path(tempfile.mkdtemp(prefix="test-build-", dir=ROOT / "site" / ".astro"))
    yield folder / "dist"
    shutil.rmtree(folder)


def build(out: Path, **settings: str) -> subprocess.CompletedProcess[str]:
    corepack = shutil.which("corepack")
    assert corepack is not None, "the build tests need Node's corepack on PATH"
    env = os.environ | {"ASTRO_TELEMETRY_DISABLED": "1"} | settings
    return subprocess.run(
        [corepack, "pnpm", "exec", "astro", "build", "--outDir", str(out)],
        cwd=ROOT / "site",
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )


def pages(out: Path) -> dict[str, str]:
    return {str(p.relative_to(out)): p.read_text(encoding="utf-8") for p in out.rglob("*.html")}


def test_public_mode_shows_no_living_name_or_year(out: Path) -> None:
    done = build(out, TREE_DATA=str(FIXTURE), SITE_MODE="public")
    assert done.returncode == 0, done.stdout + done.stderr
    html = pages(out)
    tree = html["family-tree.html"]
    assert "Example Elder" in tree, "the made-up tree was not the one built"
    for name, page in html.items():
        assert not [n for n in LIVING + NEVER if n in page], name
        assert "Born " not in page, name
        assert NOINDEX not in page, name
    assert "Former partner" not in tree


def test_family_mode_shows_names_and_marks_every_page_noindex(out: Path) -> None:
    done = build(out, TREE_DATA=str(FIXTURE), SITE_MODE="family")
    assert done.returncode == 0, done.stdout + done.stderr
    html = pages(out)
    tree = html["family-tree.html"]
    assert [n for n in [*LIVING, "Example Keeper"] if n not in tree] == []
    assert "Born 1990" in tree
    assert tree.count("Former partner") == 1
    assert "Living family are shown only as private cards." not in tree
    assert 'Years marked "about" are estimates.' in tree
    for name, page in html.items():
        assert not [n for n in NEVER if n in page], name
        assert NOINDEX in page, name


@pytest.mark.parametrize(
    ("settings", "reason"),
    [({"SITE_MODE": "everyone"}, "SITE_MODE"), ({"TREE_DATA": "/no/such/tree.json"}, "TREE_DATA")],
)
def test_a_wrong_setting_fails_the_build(out: Path, settings: dict[str, str], reason: str) -> None:
    done = build(out, **settings)
    assert done.returncode != 0
    assert reason in done.stdout + done.stderr
