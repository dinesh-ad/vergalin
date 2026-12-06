"""Ruff flags a generator context manager annotated ``-> Iterator`` (UP052, a preview rule).

typeshed marks ``@contextmanager`` on such a function as deprecated ("Use ``-> Generator[Foo]``
instead"), and the editor's type checker reports it. The pinned mypy's bundled typeshed predates
that, so mypy cannot; ruff's UP052 is the check that runs at commit and in CI. pyproject.toml turns
on that one preview rule by name (``explicit-preview-rules``), not every preview rule.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OLD = """\
import contextlib
from collections.abc import Iterator


@contextlib.contextmanager
def held() -> Iterator[int]:
    yield 1
"""


def ruff(path: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "ruff",
            "check",
            "--config",
            str(ROOT / "pyproject.toml"),
            "--select",
            "UP052",
            "--output-format",
            "concise",
            str(path),
        ],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


def test_an_iterator_context_manager_fails(tmp_path: Path) -> None:
    path = tmp_path / "old.py"
    path.write_text(OLD, encoding="utf-8")
    done = ruff(path)
    assert done.returncode == 1, done.stdout + done.stderr
    assert "UP052" in done.stdout or "context-manager-iterator" in done.stdout


def test_a_generator_context_manager_passes(tmp_path: Path) -> None:
    path = tmp_path / "new.py"
    path.write_text(OLD.replace("Iterator", "Generator"), encoding="utf-8")
    done = ruff(path)
    assert done.returncode == 0, done.stdout + done.stderr
