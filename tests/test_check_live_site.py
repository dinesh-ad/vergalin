"""scripts/check-live-site.py, run as the deploy runs it, against a local server that misbehaves.

The built folder is made up: three pages, the 404 page and the site's real _headers. The server
answers each page as the host should (the built bytes and the seven headers) unless a test changes
one answer, and the check must name the page and what is wrong. It also must not pass until the
pages hold the built bytes, and must not follow a redirect.
"""

import shutil
import subprocess
import sys
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import cast

import pytest

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "scripts" / "check-live-site.py"
HEADERS = ROOT / "site" / "public" / "_headers"
PAGES = {
    "index.html": "/",
    "privacy.html": "/privacy",
    "ta/privacy.html": "/ta/privacy",
}
POLICY = (
    "default-src 'none'; style-src 'self'; img-src 'self'; font-src 'self'; base-uri 'none';"
    " form-action 'none'; frame-ancestors 'none'"
)
GOOD_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "Content-Security-Policy": POLICY,
}

# One answer: status, headers and body. A rule may replace it per path and per request count.
Answer = tuple[int, dict[str, str], bytes]
Rule = Callable[[str, int, Answer], Answer]


@dataclass
class Site:
    """The built folder, the server's origin, the paths it was asked for, and one rule."""

    built: Path
    origin: str = ""
    asked: list[str] = field(default_factory=list)
    rule: Rule = lambda _path, _count, answer: answer


def built_folder(folder: Path) -> Path:
    for name in PAGES:
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(f"<!doctype html><title>{name}</title>", encoding="utf-8")
    (folder / "404.html").write_text("<!doctype html><title>Not found</title>", encoding="utf-8")
    shutil.copy(HEADERS, folder / "_headers")
    return folder


def quiet(_handler: BaseHTTPRequestHandler, _format: str, *_args: object) -> None:
    """Log nothing: the tests read the check's output, not the server's."""


@pytest.fixture
def site(tmp_path: Path) -> Iterator[Site]:
    state = Site(built_folder(tmp_path / "dist"))

    def get(handler: BaseHTTPRequestHandler) -> None:
        state.asked.append(handler.path)
        name = next((n for n, p in PAGES.items() if p == handler.path), None)
        answer: Answer = (
            (200, dict(GOOD_HEADERS), (state.built / name).read_bytes())
            if name is not None
            else (404, dict(GOOD_HEADERS), (state.built / "404.html").read_bytes())
        )
        # The nth request for this page; every unknown address counts as the 404 page.
        kind = [p if p in PAGES.values() else "404" for p in state.asked]
        status, headers, body = state.rule(handler.path, kind.count(kind[-1]), answer)
        handler.send_response(status)
        for key, value in headers.items():
            handler.send_header(key, value)
        handler.send_header("Content-Length", str(len(body)))
        handler.end_headers()
        handler.wfile.write(body)

    # http.server calls do_GET for a GET, a name given here as a string, as the library spells it.
    handler = cast(
        "type[BaseHTTPRequestHandler]",
        type("Handler", (BaseHTTPRequestHandler,), {"do_GET": get, "log_message": quiet}),
    )
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    state.origin = f"http://localhost:{server.server_address[1]}"
    with ThreadPoolExecutor(max_workers=1) as pool:
        pool.submit(server.serve_forever)
        try:
            yield state
        finally:
            server.shutdown()
            server.server_close()


def check(site: Site, *args: str) -> tuple[int, str]:
    done = subprocess.run(
        [sys.executable, "-B", str(CHECK), str(site.built), site.origin, "--wait", "0", *args],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    return done.returncode, done.stdout + done.stderr


def test_a_site_served_as_built_passes(site: Site) -> None:
    code, out = check(site, "--attempts", "1")
    assert code == 0, out
    assert "4 pages answer as built, with no script and the 7 headers (attempt 1 of 1)" in out


def test_every_built_page_and_an_unknown_address_are_fetched(site: Site) -> None:
    check(site, "--attempts", "1")
    assert sorted(set(PAGES.values())) == sorted(p for p in site.asked if p in PAGES.values())
    unknown = [p for p in site.asked if p not in PAGES.values()]
    assert len(unknown) == 1
    assert unknown[0].startswith("/not-a-page-")


def drop(header: str, on: str) -> Rule:
    def rule(path: str, _count: int, answer: Answer) -> Answer:
        status, headers, body = answer
        if path == on:
            headers.pop(header)
        return status, headers, body

    return rule


@pytest.mark.parametrize("header", list(GOOD_HEADERS))
def test_a_missing_header_fails_naming_the_page_and_the_header(site: Site, header: str) -> None:
    site.rule = drop(header, "/ta/privacy")
    code, out = check(site, "--attempts", "1")
    assert code == 1
    assert f"{site.origin}/ta/privacy: no {header}" in out
    assert f"{site.origin}/privacy: no" not in out


def test_a_header_missing_on_the_404_answer_fails_too(site: Site) -> None:
    site.rule = lambda path, _n, a: (a[0], {}, a[2]) if path.startswith("/not-a-page-") else a
    code, out = check(site, "--attempts", "1")
    assert code == 1
    assert "/not-a-page-" in out
    assert ": no Content-Security-Policy" in out


def test_a_policy_that_allows_scripts_fails(site: Site) -> None:
    def rule(_path: str, _count: int, answer: Answer) -> Answer:
        status, headers, body = answer
        headers["Content-Security-Policy"] = POLICY + "; script-src 'self'"
        return status, headers, body

    site.rule = rule
    code, out = check(site, "--attempts", "1")
    assert code == 1
    assert (
        f"{site.origin}/: the Content-Security-Policy has script-src 'self', expected (none)"
        in out
    )


def test_another_headers_wrong_value_fails(site: Site) -> None:
    def rule(path: str, _count: int, answer: Answer) -> Answer:
        status, headers, body = answer
        if path == "/privacy":
            headers["X-Frame-Options"] = "SAMEORIGIN"
        return status, headers, body

    site.rule = rule
    code, out = check(site, "--attempts", "1")
    assert code == 1
    assert f"{site.origin}/privacy: X-Frame-Options is 'SAMEORIGIN', expected 'DENY'" in out


def test_a_script_on_a_page_fails(site: Site) -> None:
    def rule(path: str, _count: int, answer: Answer) -> Answer:
        status, headers, body = answer
        return status, headers, body + b"<SCRIPT src=x></script>" if path == "/" else body

    site.rule = rule
    code, out = check(site, "--attempts", "1")
    assert code == 1
    assert f"{site.origin}/: holds a <script> element" in out


@pytest.mark.parametrize("status", [500, 301, 302])
def test_a_page_that_does_not_answer_200_fails_and_no_redirect_is_followed(
    site: Site, status: int
) -> None:
    def rule(path: str, _count: int, answer: Answer) -> Answer:
        _, headers, body = answer
        if path == "/privacy":
            headers["Location"] = "/"
            return status, headers, body
        return answer

    site.rule = rule
    code, out = check(site, "--attempts", "1")
    assert code == 1
    assert f"{site.origin}/privacy: answers {status}, expected 200" in out
    assert site.asked.count("/") == 1, "the redirect to / was followed"


def test_an_unknown_address_that_answers_200_fails(site: Site) -> None:
    site.rule = lambda path, _n, a: (200, a[1], a[2]) if path.startswith("/not-a-page-") else a
    code, out = check(site, "--attempts", "1")
    assert code == 1
    assert "answers 200, expected 404" in out


def old_until(count: int) -> Rule:
    """The previous deploy's bytes on every page for the first `count` requests of each."""

    def rule(_path: str, n: int, answer: Answer) -> Answer:
        status, headers, body = answer
        return status, headers, (b"<!doctype html><title>old</title>" if n <= count else body)

    return rule


def test_the_previous_deploy_never_passes(site: Site) -> None:
    site.rule = old_until(1)
    code, out = check(site, "--attempts", "1")
    assert code == 1
    assert f"{site.origin}/: is not the built file" in out


def test_it_tries_again_until_the_deploy_settles(site: Site) -> None:
    site.rule = old_until(2)
    code, out = check(site, "--attempts", "3")
    assert code == 0, out
    assert "attempt 1 of 3: 4 problems; trying again in 0 s" in out
    assert "attempt 2 of 3: 4 problems; trying again in 0 s" in out
    assert "(attempt 3 of 3)" in out


def test_it_gives_up_after_the_last_attempt_and_prints_every_problem(site: Site) -> None:
    site.rule = old_until(5)
    code, out = check(site, "--attempts", "2")
    assert code == 1
    assert out.count("is not the built file") == 4


def test_a_server_that_does_not_answer_fails(site: Site) -> None:
    site.origin = "http://localhost:9"
    code, out = check(site, "--attempts", "1")
    assert code == 1
    assert "http://localhost:9/: no answer (" in out


def test_the_defaults_are_ten_attempts_thirty_seconds_apart() -> None:
    text = CHECK.read_text(encoding="utf-8")
    assert 'parser.add_argument("--attempts", type=int, default=10)' in text
    assert 'parser.add_argument("--wait", type=float, default=30.0)' in text
