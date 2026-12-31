"""The vendored files are unchanged copies, byte for byte, of the commit named with each one.

A copy is refreshed only by copying the file again from its source and updating its line here.
"""

import hashlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

RECORDED = {
    # Vercroft/engineering-practices at 10f9cfebb23e4d020164d764b493353882750a43, MIT (REUSE.toml).
    "scripts/check-suppressions.sh": (
        "c48bd139199e9d45f0d3394d4bb49207d687ce87710543dd94f6be445c665add"
    ),
}


@pytest.mark.parametrize(("path", "sha256"), RECORDED.items())
def test_vendored_file_matches_its_recorded_sha256(path: str, sha256: str) -> None:
    assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == sha256
