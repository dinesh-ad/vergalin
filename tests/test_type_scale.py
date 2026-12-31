"""Every step of both looks' fluid type scales still reaches 200% when the page is zoomed.

Each --step-* token of the family site's global.css and each --type-* token of the public site's
river.css is clamp(smallest rem, a rem + b vw, largest rem). Zooming makes the viewport
narrower in CSS px, so the vw part shrinks while the rem parts grow. The text still doubles by the
browser's largest zoom (500%) as long as the largest size is at most 2.5 times the smallest:
"The maximum value must be less than or equal to 2.5 times the minimum value" ("Addressing
Accessibility Concerns With Using Fluid Type", Smashing Magazine, November 2023,
https://www.smashingmagazine.com/2023/11/addressing-accessibility-concerns-fluid-type/, read
2026-12-05). WCAG 1.4.4 asks for 200% "using at least one text scaling mechanism supported by user
agents". The rendered pages are checked at each zoom level by site/scripts/accessibility.mjs.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CSS = ROOT / "site" / "src" / "styles" / "global.css"
RIVER = ROOT / "site" / "src" / "river" / "river.css"
MOST = 2.5
STEPS = tuple(f"--step-{n}" for n in ("-2", "-1", "0", "1", "2", "3", "4", "5"))
TOKEN = re.compile(
    r"^\s*(--(?:step-[-0-9]+|type-[a-z-]+)):\s*clamp\(\s*([0-9.]+)rem\s*,\s*[-0-9.]+rem\s*\+\s*[-0-9.]+vw\s*,"
    r"\s*([0-9.]+)rem\s*\)\s*;",
    re.MULTILINE,
)
# Any declaration of a step, whatever its value, so a step written another way is not skipped.
DECLARED = re.compile(r"^\s*(--(?:step-[-0-9]+|type-[a-z-]+)):", re.MULTILINE)


def steps(css: str) -> dict[str, tuple[float, float]]:
    """Each step's smallest and largest size, in rem."""
    return {name: (float(low), float(high)) for name, low, high in TOKEN.findall(css)}


def too_wide(css: str) -> list[str]:
    """The steps whose largest size is more than 2.5 times their smallest."""
    return [
        f"{name}: {high} rem is {high / low:.2f} times {low} rem"
        for name, (low, high) in steps(css).items()
        if high > MOST * low
    ]


@pytest.fixture(scope="module")
def css() -> str:
    return CSS.read_text(encoding="utf-8")


def test_every_step_is_read(css: str) -> None:
    assert tuple(steps(css)) == STEPS
    assert tuple(DECLARED.findall(css)) == STEPS, (
        "a step is written in a form this test cannot read"
    )


def test_every_step_doubles_by_500_percent_zoom(css: str) -> None:
    assert too_wide(css) == []


def test_every_size_of_the_public_site_doubles_by_500_percent_zoom() -> None:
    """Each --type-* token is read, and none is too wide."""
    css = RIVER.read_text(encoding="utf-8")
    assert len(steps(css)) > 1
    assert tuple(steps(css)) == tuple(DECLARED.findall(css))
    assert too_wide(css) == []


def test_a_step_wider_than_two_and_a_half_times_fails() -> None:
    css = ":root {\n  --step-9: clamp(1rem, 0.5rem + 3vw, 2.6rem);\n}\n"
    assert too_wide(css) == ["--step-9: 2.6 rem is 2.60 times 1.0 rem"]


def test_a_step_of_exactly_two_and_a_half_times_passes() -> None:
    assert too_wide(":root {\n  --step-9: clamp(1rem, 0.5rem + 3vw, 2.5rem);\n}\n") == []
