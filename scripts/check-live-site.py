#!/usr/bin/env python3
"""Check the live site after a deploy: every built page is served, as built, with its headers.

Every page the build wrote (each *.html of the built folder) is fetched from the live site at the
address the host gives it: index.html at /, ta/privacy.html at /ta/privacy. 404.html is fetched at
an address that does not exist, which must answer 404. Each page must answer 200 (redirects are not
followed), hold exactly the built file's bytes, hold no <script>, and carry the seven headers that
scripts/check-headers.py requires: its Content-Security-Policy compared directive by directive with
that script's policy, and the other six with their values in the built _headers. A finding names
the page and the header.

The host spreads a deploy to every location over time and gives no figure (its documentation:
"Deployment changes take time to reach every location on [its] network", read 2026-12-05), so the
whole check runs again until it passes: 10 attempts, 30 seconds apart by default. A page is settled
only when it holds the built bytes, so the check never passes against the previous deploy. Only the
standard library; it sends nothing but GET requests.

Usage: check-live-site.py <built folder> <origin> [--attempts N] [--wait SECONDS]
"""

import argparse
import hashlib
import http.client
import importlib.util
import re
import secrets
import sys
import time
from pathlib import Path
from types import ModuleType
from typing import Final
from urllib.parse import urlsplit

HEADERS_CHECK: Final = Path(__file__).with_name("check-headers.py")
SCRIPT: Final = re.compile(rb"<script\b", re.IGNORECASE)
NOT_FOUND_PAGE: Final = "404.html"
TIMEOUT: Final = 20
USER_AGENT: Final = "vergalin-live-check"


def load_header_check() -> ModuleType:
    """scripts/check-headers.py, whose file name is not an importable module name."""
    spec = importlib.util.spec_from_file_location("check_headers", HEADERS_CHECK)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {HEADERS_CHECK}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


HEADERS = load_header_check()
REQUIRED: Final[tuple[str, ...]] = HEADERS.REQUIRED


def address(name: str) -> str:
    """Return the address the host serves a built page at."""
    if name == "index.html":
        return "/"
    return "/" + name.removesuffix(".html")


def built_headers(built: Path) -> dict[str, str]:
    """Return the headers of the built _headers' "/*" block, by lower-case name."""
    found: dict[str, str] = {}
    current: str | None = None
    for raw in (built / "_headers").read_text(encoding="utf-8").split("\n"):
        line = raw.removesuffix("\r")
        if not line.strip() or line.startswith("#"):
            continue
        if HEADERS.PATH_RULE.match(line):
            current = line
            continue
        header = HEADERS.HEADER_RULE.match(line)
        if header is not None and current == HEADERS.EVERY_PATH:
            found[header[1].lower()] = header[2].strip()
    return found


def fetch(origin: str, path: str) -> tuple[int, dict[str, str], bytes]:
    """GET one path, following no redirect: its status, headers by lower-case name and body."""
    parts = urlsplit(origin)
    host = parts.netloc
    connection = (
        http.client.HTTPSConnection(host, timeout=TIMEOUT)
        if parts.scheme == "https"
        else http.client.HTTPConnection(host, timeout=TIMEOUT)
    )
    try:
        connection.request("GET", path, headers={"User-Agent": USER_AGENT})
        response = connection.getresponse()
        headers = {name.lower(): value for name, value in response.getheaders()}
        return response.status, headers, response.read()
    finally:
        connection.close()


def page_problems(
    url: str,
    status: int,
    headers: dict[str, str],
    body: bytes,
    want_status: int,
    want_body: bytes,
    want_headers: dict[str, str],
) -> list[str]:
    """Every way one response differs from the built page."""
    found: list[str] = []
    if status != want_status:
        found.append(f"{url}: answers {status}, expected {want_status}")
    if hashlib.sha256(body).digest() != hashlib.sha256(want_body).digest():
        found.append(f"{url}: is not the built file")
    if SCRIPT.search(body):
        found.append(f"{url}: holds a <script> element")
    for name in REQUIRED:
        value = headers.get(name.lower())
        if value is None:
            found.append(f"{url}: no {name}")
        elif name == "Content-Security-Policy":
            policy: list[str] = HEADERS.policy_problems(value, url)
            found += policy
        elif value != want_headers.get(name.lower()):
            expected = want_headers.get(name.lower())
            found.append(f"{url}: {name} is {value!r}, expected {expected!r}")
    return found


def problems(built: Path, origin: str) -> tuple[int, list[str]]:
    """Fetch every built page once: how many, and every problem found."""
    want_headers = built_headers(built)
    names = sorted(p.relative_to(built).as_posix() for p in built.rglob("*.html"))
    found: list[str] = []
    for name in names:
        if name == NOT_FOUND_PAGE:
            path, want_status = f"/not-a-page-{secrets.token_hex(8)}", 404
        else:
            path, want_status = address(name), 200
        url = origin + path
        try:
            status, headers, body = fetch(origin, path)
        except (OSError, http.client.HTTPException) as error:
            found.append(f"{url}: no answer ({error})")
            continue
        want_body = (built / name).read_bytes()
        found += page_problems(url, status, headers, body, want_status, want_body, want_headers)
    return len(names), found


def main(argv: list[str]) -> int:
    """Check the live site, attempt after attempt, until it passes or the attempts run out."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("built", type=Path)
    parser.add_argument("origin")
    parser.add_argument("--attempts", type=int, default=10)
    parser.add_argument("--wait", type=float, default=30.0)
    args = parser.parse_args(argv)
    origin = args.origin.rstrip("/")
    if urlsplit(origin).scheme not in {"https", "http"}:
        print(f"{origin}: not an http or https origin", file=sys.stderr)
        return 2
    found: list[str] = []
    for attempt in range(1, args.attempts + 1):
        count, found = problems(args.built, origin)
        if not found:
            print(
                f"{origin}: {count} pages answer as built, with no script and the"
                f" {len(REQUIRED)} headers (attempt {attempt} of {args.attempts})"
            )
            return 0
        if attempt < args.attempts:
            print(
                f"attempt {attempt} of {args.attempts}: {len(found)} problems;"
                f" trying again in {args.wait:g} s",
                file=sys.stderr,
            )
            time.sleep(args.wait)
    for line in found:
        print(line, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
