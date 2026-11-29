#!/usr/bin/env python3
"""Check the built site: no script or inline style, every page names its language, little glass.

The content security policy allows only the site's own stylesheet, images and fonts and no
script, so a built page must hold no <script>, <style>, style attribute or on* event attribute,
and the build must write no JavaScript file. Every page sets <html lang> to "en" or "ta", and
every image has an alt attribute. No page has more than three elements of the class "glass" (the
glass rules in docs/decisions/2026-11-29-the-rich-hero-and-glass.md). No page has a form, except
the one sign-out form a family mode build has: auth/sign-out.html posts to /auth/logout
(docs/decisions/2026-11-29-family-sign-in-pages.md).
Usage: check-built-site.py <the built folder, site/dist>
"""

import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Final, override

LANGS: Final = frozenset({"en", "ta"})
SCRIPT_SUFFIXES: Final = frozenset({".js", ".mjs", ".cjs"})
MOST_GLASS: Final = 3
SIGN_OUT_PAGE: Final = Path("auth/sign-out.html")
SIGN_OUT_FORM: Final = {"method": "post", "action": "/auth/logout"}


class Page(HTMLParser):
    """Collect what the policy would refuse, and the page's language."""

    def __init__(self, *, sign_out: bool = False) -> None:
        """Start with nothing found; the sign-out page may hold one sign-out form."""
        super().__init__()
        self.sign_out = sign_out
        self.problems: list[str] = []
        self.lang: str | None = None
        self.glass = 0

    @override
    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        names = {name for name, _ in attrs}
        if tag in {"script", "style"}:
            self.problems.append(f"line {self.getpos()[0]}: a <{tag}> element")
        if "style" in names:
            self.problems.append(f"line {self.getpos()[0]}: a style attribute on <{tag}>")
        handlers = sorted(name for name in names if name.startswith("on"))
        if handlers:
            self.problems.append(f"line {self.getpos()[0]}: {', '.join(handlers)} on <{tag}>")
        if tag == "form":
            form = {name: (value or "").lower() for name, value in attrs if name in SIGN_OUT_FORM}
            if not self.sign_out or form != SIGN_OUT_FORM:
                self.problems.append(f"line {self.getpos()[0]}: a <form> element")
            self.sign_out = False  # one sign-out form, no more
        if tag == "img" and "alt" not in names:
            self.problems.append(f"line {self.getpos()[0]}: an <img> without alt")
        if tag == "html":
            self.lang = dict(attrs).get("lang")
        if "glass" in (dict(attrs).get("class") or "").split():
            self.glass += 1


def problems(built: Path) -> list[str]:
    """Return every rule the built folder breaks, one line each."""
    found = []
    for path in sorted(p for p in built.rglob("*") if p.is_file()):
        name = path.relative_to(built)
        if path.suffix in SCRIPT_SUFFIXES:
            found.append(f"{name}: a script file")
        elif path.suffix == ".html":
            page = Page(sign_out=name == SIGN_OUT_PAGE)
            page.feed(path.read_text(encoding="utf-8"))
            found += [f"{name}: {problem}" for problem in page.problems]
            if page.lang not in LANGS:
                found.append(f"{name}: <html lang> is {page.lang!r}, not en or ta")
            if page.glass > MOST_GLASS:
                found.append(f"{name}: {page.glass} glass elements, more than {MOST_GLASS}")
    return found


def main(argv: list[str]) -> int:
    """Check the given built folder."""
    if len(argv) != 1 or not Path(argv[0]).is_dir():
        print("usage: check-built-site.py <the built folder, site/dist>", file=sys.stderr)
        return 2
    found = problems(Path(argv[0]))
    for line in found:
        print(line, file=sys.stderr)
    if found:
        return 1
    print(
        f"{argv[0]}: no script, no inline style, every page names its language,"
        f" no page has more than {MOST_GLASS} glass elements,"
        " and no page has a form but the sign-out page"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
