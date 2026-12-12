"""OSV-Scanner's workflows keep the rules no tool in CI enforces (engineering-practices §4.7).

Checked, so not repeated here: zizmor and every other test pass both a tag-only image and
`security-events: write` on these jobs, so both are tested below; Gate summary's `needs` is
covered by test_gate_summary.py.
"""

import re
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"
CI = (WORKFLOWS / "ci.yml").read_text(encoding="utf-8")
WEEKLY = (WORKFLOWS / "osv-scanner-weekly.yml").read_text(encoding="utf-8")


def job(text: str, name: str) -> str:
    found = re.search(rf"\n  {name}:\n(.*?)(?=\n  [a-z-]+:\n|\n\S|\Z)", text, flags=re.S)
    assert found is not None, name
    return found.group(1)


def permissions(scan: str) -> str:
    found = re.search(r"\n    permissions:\n((?:      .*\n)+)", scan)
    assert found is not None
    return found.group(1)


def test_both_scans_may_only_read_the_repository() -> None:
    """§7B.5, least privilege; read-only also means no SARIF upload."""
    for text in (CI, WEEKLY):
        assert permissions(job(text, "osv-scanner")) == "      contents: read\n"


def test_both_scans_run_the_scanner_image_by_digest() -> None:
    """§7B.4: a container image is pinned by sha256 digest, since a tag can move."""
    for text in (CI, WEEKLY):
        assert re.search(
            r"uses: docker://ghcr\.io/google/osv-scanner-action@sha256:[0-9a-f]{64} ",
            job(text, "osv-scanner"),
        )


def test_a_pull_request_changing_a_lockfile_its_exceptions_or_an_osv_workflow_is_scanned() -> None:
    """CONTRIBUTING.md, OSV-Scanner: a pull request is scanned only when it changes a lockfile, its
    exceptions (osv-scanner.toml) or an OSV workflow."""
    pattern = re.search(r"grep -qE '([^']+)'", job(CI, "osv-scanner"))
    assert pattern is not None
    for path in (
        "uv.lock",
        "site/osv-scanner.toml",
        ".github/workflows/ci.yml",
        ".github/workflows/osv-scanner-weekly.yml",
    ):
        assert re.search(pattern.group(1), path), path
    for path in ("registers/x.toml", "scripts/check-registers.py", "pyproject.toml"):
        assert not re.search(pattern.group(1), path), path
