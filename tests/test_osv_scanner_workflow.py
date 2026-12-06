"""OSV-Scanner checks the locked dependencies for known vulnerabilities, read-only.

In ci.yml it scans a pull request only when it changes a lockfile or an OSV workflow, so a new
advisory does not block an unrelated pull request, and every push to main; the job still runs, and
Gate summary needs it.
osv-scanner-weekly.yml scans every lockfile each Monday, which is what finds new advisories. Both
run Google's scanner image pinned by digest (a tag can move) with read-only contents and no SARIF
upload: a finding fails the job, and its log lists it.
"""

import re
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"
CI = (WORKFLOWS / "ci.yml").read_text(encoding="utf-8")
WEEKLY = (WORKFLOWS / "osv-scanner-weekly.yml").read_text(encoding="utf-8")


def code(text: str) -> str:
    """The workflow without its comment lines, which may well say what it does not do."""
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))


IMAGE = re.compile(
    r"uses: docker://ghcr\.io/google/osv-scanner-action@sha256:[0-9a-f]{64} # v\d+\.\d+\.\d+\n"
)
ARGS = "args: --lockfile=uv.lock --lockfile=site/pnpm-lock.yaml --lockfile=deploy/pnpm-lock.yaml\n"


def job(text: str, name: str) -> str:
    found = re.search(rf"\n  {name}:\n(.*?)(?=\n  [a-z-]+:\n|\n\S|\Z)", text, flags=re.S)
    assert found is not None, name
    return found.group(1)


def test_the_pull_request_scan_is_read_only_and_pinned_by_digest() -> None:
    scan = job(CI, "osv-scanner")
    assert "permissions:\n      contents: read\n" in scan
    assert "write" not in scan
    assert IMAGE.search(scan)
    assert ARGS in scan
    assert "sarif" not in code(scan).lower()


def test_it_scans_only_when_a_lockfile_or_an_osv_workflow_changes() -> None:
    scan = job(CI, "osv-scanner")
    assert "\n    if:" not in scan, "the job itself always runs, so Gate summary sees it"
    assert "if: steps.scope.outputs.lockfiles == 'true'" in scan
    pattern = re.search(r"grep -qE '([^']+)'", scan)
    assert pattern is not None
    for path in (
        "uv.lock",
        "site/pnpm-lock.yaml",
        "deploy/pnpm-lock.yaml",
        "a/package-lock.json",
        ".github/workflows/ci.yml",
        ".github/workflows/osv-scanner-weekly.yml",
    ):
        assert re.search(pattern.group(1), path, flags=re.M), path
    for path in ("site/src/pages/index.astro", "site/package.json", "pyproject.toml"):
        assert not re.search(pattern.group(1), path, flags=re.M), path


def test_a_push_to_main_scans_everything() -> None:
    scan = job(CI, "osv-scanner")
    assert 'if [ "$EVENT" != "pull_request" ]; then' in scan
    assert "EVENT: ${{ github.event_name }}" in scan


def test_the_gate_summary_needs_it() -> None:
    needs = re.search(r"\n    needs: \[([^\]]*)\]", job(CI, "gate-summary"))
    assert needs is not None
    assert "osv-scanner" in [n.strip() for n in needs.group(1).split(",")]


def test_the_weekly_scan_always_scans_every_lockfile_read_only() -> None:
    assert re.search(r"\non:\n  schedule:\n    - cron: \"[^\"]+\"\n  workflow_dispatch:\n", WEEKLY)
    assert "\npermissions: {}\n" in WEEKLY
    scan = job(WEEKLY, "osv-scanner")
    assert "permissions:\n      contents: read\n" in scan
    assert "write" not in code(WEEKLY)
    assert "if:" not in scan
    assert IMAGE.search(scan)
    assert ARGS in scan
    assert "sarif" not in code(WEEKLY).lower()
