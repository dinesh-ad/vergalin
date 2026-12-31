"""One Python version, stated in every place that names one.

``.python-version`` is the declaration: the exact patch that uv installs, locally and in CI, and
the only Python anything here runs on. mypy checks against its feature release, and
``requires-python`` is a range within that feature release, from the oldest patch that is accepted,
not an exact patch: Dependabot's uv job installs the newest patch of the feature release it reads
and then locks, so an exact ``==`` would refuse the next patch. uv writes the same range into
``uv.lock``.
"""

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = (ROOT / ".python-version").read_text().strip()


def _feature_release() -> tuple[int, int]:
    major, minor, _patch = (int(part) for part in VERSION.split("."))
    return major, minor


def _requires_python(path: Path) -> str:
    data = tomllib.loads(path.read_text())
    project = data.get("project", data)
    return str(project["requires-python"]).replace(" ", "")


def test_the_declaration_is_an_exact_version() -> None:
    assert re.fullmatch(r"\d+\.\d+\.\d+", VERSION), VERSION


def test_requires_python_is_a_range_of_the_feature_release_that_holds_the_declared_patch() -> None:
    major, minor = _feature_release()
    requires = _requires_python(ROOT / "pyproject.toml")
    found = re.fullmatch(rf">={major}\.{minor}\.(\d+),<{major}\.{minor + 1}", requires)
    assert found is not None, (requires, VERSION)
    assert int(found.group(1)) <= int(VERSION.split(".")[2]), (requires, VERSION)


def test_uv_lock_records_the_same_range() -> None:
    assert _requires_python(ROOT / "uv.lock") == _requires_python(ROOT / "pyproject.toml")


def test_mypy_checks_against_the_same_feature_release() -> None:
    """A silent drift: mypy would check another Python, and no tool would fail."""
    major, minor = _feature_release()
    config = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert config["tool"]["mypy"]["python_version"] == f"{major}.{minor}", VERSION
