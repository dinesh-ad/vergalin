"""The made-up trees' data: years only, never a day or a month.

The public site shows no family and this repository holds no tree of its own
(docs/decisions/2026-12-05-a-general-public-site.md). It still holds the made-up trees the build
tests use, under tests/fixtures/tree/, and like every file here they hold years only: a person who
has died carries only the fields in DECEASED_FIELDS, every year is four figures (or null for
someone who has died), and no text or key is a full date (docs/invariants.md).
"""

import json
from collections.abc import Iterator
from pathlib import Path
from typing import cast

import pytest
from privacy_patterns import FULL_DATE

ROOT = Path(__file__).resolve().parents[1]
# Someone who has died: these fields and no other, so none can hold a day or a month.
DECEASED_FIELDS = frozenset(
    {"id", "en", "ta", "gender", "born", "died", "approx", "photo"}
    | {"partner", "children", "birthOrder", "from"}
)
YEARS = ("born", "died", "actualBorn")
MADE_UP = ROOT / "tests" / "fixtures" / "tree"

type Entry = dict[str, object]


def _walk(person: Entry, where: str) -> Iterator[tuple[str, Entry]]:
    """The person, their partner and all their descendants, each with where it is in the tree."""
    yield where, person
    partner = person.get("partner")
    if isinstance(partner, dict):
        yield from _walk(cast("Entry", partner), f"{where}/partner")
    for index, child in enumerate(cast("list[Entry]", person.get("children", []))):
        yield from _walk(child, f"{where}/children[{index}]")


def _everyone(tree: Path) -> list[tuple[str, Entry]]:
    data = json.loads(tree.read_text(encoding="utf-8"))
    return [
        found
        for family in data["families"]
        if "root" in family
        for found in _walk(family["root"], family["id"])
    ]


# Years only (docs/invariants.md): no field for a day or a month, no full date in any text


def deceased_problems(tree: Path) -> list[str]:
    """Each person who has died with a field outside the list."""
    return [
        f"{where}: carries {field}"
        for where, person in _everyone(tree)
        if person.get("living") is not True
        for field in person
        if field not in DECEASED_FIELDS
    ]


def year_problems(tree: Path) -> list[str]:
    """Each year that is not four figures, or null for someone who has died."""
    return [
        f"{where}: {field} is not a four-digit year"
        for where, person in _everyone(tree)
        for field in YEARS
        if field in person and not _is_year(person[field], person)
    ]


def _is_year(value: object, person: Entry) -> bool:
    if value is None:
        return person.get("living") is not True
    return isinstance(value, int) and 1000 <= value <= 9999


def _texts(node: object, where: str) -> Iterator[tuple[str, str]]:
    """Every text and number of a file, and every key, with its place."""
    if isinstance(node, dict):
        for key, value in node.items():
            yield f"{where}.{key}", str(key)
            yield from _texts(value, f"{where}.{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from _texts(value, f"{where}[{index}]")
    elif isinstance(node, str | int | float) and not isinstance(node, bool):
        yield where, str(node)


def date_problems(file: Path) -> list[str]:
    """Each place in a JSON file that holds a full date."""
    data = json.loads(file.read_text(encoding="utf-8"))
    return [f"{where}: a full date" for where, text in _texts(data, "") if FULL_DATE.search(text)]


def _made_up_trees() -> list[Path]:
    return [f for f in sorted(MADE_UP.glob("*.json")) if f.name != "creator-view.json"]


def test_every_made_up_file_holds_years_only() -> None:
    assert len(_made_up_trees()) == 4
    for file in _made_up_trees():
        assert year_problems(file) == [], file.name
    for file in sorted(MADE_UP.iterdir()):
        if file.suffix == ".json":
            assert date_problems(file) == [], file.name


def _dead(**fields: object) -> Path:
    person: Entry = {"en": None, "ta": None, "gender": "man", "born": None, "died": None}
    tree = Path("family-tree.json")
    tree.write_text(json.dumps({"families": [{"id": "a", "title": "A", "root": person | fields}]}))
    return tree


@pytest.mark.parametrize(
    "field", ["birthDate", "birthday", "dob", "bornOn", "month", "day", "bornMonth", "note"]
)
def test_a_field_for_a_day_or_a_month_fails(field: str) -> None:
    assert deceased_problems(_dead(**{field: 3})) == [f"a: carries {field}"]


@pytest.mark.parametrize("field", ["born", "died"])
@pytest.mark.parametrize(
    "value", ["1990", "12 March 1990", 19900312, 90, 0, -1990, 1990.5, 1990.0, True, [1990]]
)
def test_a_year_that_is_not_four_figures_fails(field: str, value: object) -> None:
    assert year_problems(_dead(**{field: value})) == [f"a: {field} is not a four-digit year"]


@pytest.mark.parametrize("value", [None, 1000, 1990, 9999])
def test_a_year_or_nothing_passes(value: object) -> None:
    assert year_problems(_dead(born=value, died=value)) == []


def test_a_living_persons_year_is_never_null() -> None:
    tree = _dead(children=[{"living": True, "born": None, "actualBorn": "1990"}])
    assert year_problems(tree) == [
        "a/children[0]: born is not a four-digit year",
        "a/children[0]: actualBorn is not a four-digit year",
    ]


@pytest.mark.parametrize("text", ["12 March 1990", "1990-03-12", "7 \u0bae\u0bc7 1985"])
def test_a_full_date_in_any_text_fails(text: str) -> None:
    assert date_problems(_dead(en=f"Example {text}")) == [".families[0].root.en: a full date"]
    assert date_problems(_dead(**{text: 1})) == [f".families[0].root.{text}: a full date"]
