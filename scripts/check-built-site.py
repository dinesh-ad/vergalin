#!/usr/bin/env python3
"""Check the built site: no script or inline style, every page names its language, little glass.

The content security policy allows only the site's own stylesheet, images and fonts and no
script, so a built page must hold no <script>, <style>, style attribute or on* event attribute,
and the build must write no JavaScript file. Every page sets <html lang> to "en" or "ta", and
every image has an alt attribute. No page has more than three elements of the class "glass" (the
glass rules in docs/decisions/2026-11-29-the-rich-hero-and-glass.md). No page has a form, except
in a family mode build, which is the build with auth/sign-out.html: that page holds one sign-out
form, posted to /auth/logout (docs/decisions/2026-11-29-family-sign-in-pages.md), and every page
may hold the colour scheme switch, at most two forms posted to /prefs/theme, in its header and
footer (docs/decisions/2026-12-01-space-glass-and-two-schemes.md). A public build holds none.
No page holds a full date, in its text or its attributes, but the privacy pages' own date inside
<time>: no one's birth date is ever shown, only a year (docs/invariants.md). Attributes that hold
drawing, style or file data are not read as text. A finding never shows the date.
Usage: check-built-site.py <the built folder, site/dist>
"""

import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Final, override

from privacy_patterns import FULL_DATE

LANGS: Final = frozenset({"en", "ta"})
SCRIPT_SUFFIXES: Final = frozenset({".js", ".mjs", ".cjs"})
MOST_GLASS: Final = 3
SIGN_OUT_PAGE: Final = Path("auth/sign-out.html")
SIGN_OUT_FORM: Final = {"method": "post", "action": "/auth/logout"}
SCHEME_FORM: Final = {"method": "post", "action": "/prefs/theme"}
MOST_SCHEME_FORMS: Final = 2
# The privacy pages state their effective date in <time>; nowhere else may a full date appear.
DATED_PAGES: Final = frozenset({Path("privacy.html"), Path("ta/privacy.html")})
NOT_TEXT: Final = frozenset({"class", "d", "points", "viewbox", "transform", "src", "srcset"})


class Page(HTMLParser):
    """Collect what the policy would refuse, and the page's language."""

    def __init__(self, *, sign_out: bool = False, schemes: int = 0, dated: bool = False) -> None:
        """Start with nothing found.

        The sign-out page may hold one sign-out form, a family page `schemes` scheme forms, and a
        dated page a full date inside <time>.
        """
        super().__init__()
        self.sign_out = sign_out
        self.schemes = schemes
        self.dated = dated
        self.in_time = 0
        self.problems: list[str] = []
        self.lang: str | None = None
        self.glass = 0

    @override
    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        names = {name for name, _ in attrs}
        self.in_time += tag == "time"
        for name, value in attrs:
            own = self.dated and tag == "time" and name == "datetime"
            if value and name not in NOT_TEXT and not own and FULL_DATE.search(value):
                self.problems.append(f"line {self.getpos()[0]}: a full date in {name}")
        if tag in {"script", "style"}:
            self.problems.append(f"line {self.getpos()[0]}: a <{tag}> element")
        if "style" in names:
            self.problems.append(f"line {self.getpos()[0]}: a style attribute on <{tag}>")
        handlers = sorted(name for name in names if name.startswith("on"))
        if handlers:
            self.problems.append(f"line {self.getpos()[0]}: {', '.join(handlers)} on <{tag}>")
        if tag == "form":
            form = {name: (value or "").lower() for name, value in attrs if name in SIGN_OUT_FORM}
            if self.sign_out and form == SIGN_OUT_FORM:
                self.sign_out = False  # one sign-out form, no more
            elif self.schemes > 0 and form == SCHEME_FORM:
                self.schemes -= 1
            else:
                self.problems.append(f"line {self.getpos()[0]}: a <form> element")
        if tag == "img" and "alt" not in names:
            self.problems.append(f"line {self.getpos()[0]}: an <img> without alt")
        if tag == "html":
            self.lang = dict(attrs).get("lang")
        if "glass" in (dict(attrs).get("class") or "").split():
            self.glass += 1

    @override
    def handle_endtag(self, tag: str) -> None:
        self.in_time -= tag == "time" and self.in_time > 0

    @override
    def handle_data(self, data: str) -> None:
        if not (self.dated and self.in_time) and FULL_DATE.search(data):
            self.problems.append(f"line {self.getpos()[0]}: a full date in the text")


def problems(built: Path) -> list[str]:
    """Return every rule the built folder breaks, one line each."""
    found = []
    family = (built / SIGN_OUT_PAGE).is_file()
    for path in sorted(p for p in built.rglob("*") if p.is_file()):
        name = path.relative_to(built)
        if path.suffix in SCRIPT_SUFFIXES:
            found.append(f"{name}: a script file")
        elif path.suffix == ".html":
            page = Page(
                sign_out=name == SIGN_OUT_PAGE,
                schemes=MOST_SCHEME_FORMS if family else 0,
                dated=name in DATED_PAGES,
            )
            page.feed(path.read_text(encoding="utf-8"))
            page.close()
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
        f"{argv[0]}: no script, no inline style, no full date, every page names its language,"
        f" no page has more than {MOST_GLASS} glass elements,"
        " and no page has a form but the sign-out page and a family page's scheme switch"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
