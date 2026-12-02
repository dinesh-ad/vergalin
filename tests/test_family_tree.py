"""The public family tree's data: the living stay private, and the photos agree with the tree.

A living person is {"living": true} and nothing that tells who they are: no name, Tamil name,
years, gender or photo, only the fields in LIVING_FIELDS. The one exception is the creator of the
tree, who carries a name in each language and no partner or children on the public tree, and
there is exactly one creator. This guards the family's privacy, so a field not on the list fails
too. The tree holds only the blood families in BLOOD_FAMILIES (CONTRIBUTING.md, "Partners").

A person's "photo" is the switch: null keeps the photo private, "<id>.jpg" shows that file from
site/src/assets/photos/. Anything committed to this public repository is public even if no page
shows it, so a photo no person names must not be there, and a named photo must be there.
"""

import json
from collections.abc import Iterator
from pathlib import Path
from typing import cast

import pytest
from privacy_patterns import FULL_DATE

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "site" / "src" / "data" / "family-tree.json"
PHOTOS = ROOT / "site" / "src" / "assets" / "photos"
# A living person's only fields: the line down to the creator, the creator mark, the count of their
# own family, a partner, children, and the family a partner comes from. The creator adds a name,
# and has no partner or children on the public tree.
LIVING_FIELDS = frozenset({"living", "line", "creator", "family", "partner", "children", "from"})
CREATOR_FIELDS = (LIVING_FIELDS - {"partner", "children"}) | {"en", "ta"}
# The blood families of the creator's line; a new one is added here, in review.
BLOOD_FAMILIES = frozenset({"vahuran", "chinnathambi"})

# Someone who has died: these fields and no other, so none can hold a day or a month.
DECEASED_FIELDS = frozenset(
    {"id", "en", "ta", "gender", "born", "died", "approx", "photo"}
    | {"partner", "children", "birthOrder", "from"}
)
YEARS = ("born", "died", "actualBorn")
MADE_UP = ROOT / "tests" / "fixtures" / "tree"

type Entry = dict[str, object]
CREATOR: Entry = {"living": True, "creator": True, "en": "K", "ta": "K"}  # for the tests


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


def living_problems(tree: Path) -> list[str]:
    """Each living person who carries more than the list allows, and a creator count not 1."""
    found = []
    creators = 0
    for where, person in _everyone(tree):
        if person.get("living") is not True:
            continue
        creator = person.get("creator") is True
        creators += creator
        allowed = CREATOR_FIELDS if creator else LIVING_FIELDS
        found += [
            f"{where}: a living person carries {field}" for field in person if field not in allowed
        ]
    if creators != 1:
        found.append(f"the tree has {creators} creators, not exactly one")
    return found


def photo_problems(tree: Path, photos: Path) -> list[str]:
    named = {str(p["photo"]) for _, p in _everyone(tree) if p.get("photo") is not None}
    present = {f.name for f in photos.iterdir() if f.is_file()} if photos.is_dir() else set()
    return [
        f"{name}: no person shows it, so it must not be here" for name in sorted(present - named)
    ] + [f"{name}: a person shows it, but it is not here" for name in sorted(named - present)]


def _tree(folder: Path, photo: str | None) -> Path:
    person = {"id": "a01", "en": None, "ta": None, "gender": "man", "photo": photo}
    tree = folder / "family-tree.json"
    tree.write_text(json.dumps({"families": [{"id": "a", "title": "A", "root": person}]}))
    return tree


def family_problems(tree: Path) -> list[str]:
    """Every family that is not one of the blood families, or is not a family of people."""
    found = []
    for family in json.loads(tree.read_text(encoding="utf-8"))["families"]:
        name = family.get("id")
        if name not in BLOOD_FAMILIES:
            found.append(f"{name}: not one of the blood families")
        if not isinstance(family.get("root"), dict):
            found.append(f"{name}: has no root person")
        if "groups" in family:
            found.append(f"{name}: carries groups")
    return found


def test_the_photos_and_the_tree_agree() -> None:
    assert photo_problems(TREE, PHOTOS) == []


def test_a_photo_no_person_shows_fails(throwaway: Path) -> None:
    (throwaway / "photos").mkdir()
    (throwaway / "photos" / "a01.jpg").write_bytes(b"")
    assert photo_problems(_tree(throwaway, None), throwaway / "photos") == [
        "a01.jpg: no person shows it, so it must not be here"
    ]


def test_a_named_photo_that_is_missing_fails(throwaway: Path) -> None:
    assert photo_problems(_tree(throwaway, "a01.jpg"), throwaway / "photos") == [
        "a01.jpg: a person shows it, but it is not here"
    ]


def test_the_tree_keeps_every_living_person_private() -> None:
    assert living_problems(TREE) == []


def test_every_person_who_has_died_has_an_id_and_a_gender() -> None:
    for where, person in _everyone(TREE):
        if person.get("living") is not True:
            assert isinstance(person.get("id"), str), where
            assert person.get("gender") in {"man", "woman"}, where


def _family(*children: Entry, creator: Entry | None = CREATOR) -> Path:
    """A one-family tree in the throwaway folder: a deceased man, his living wife, the children."""
    deceased = {"en": None, "ta": None, "gender": "man", "born": None, "died": None, "photo": None}
    last = [] if creator is None else [creator]
    person = deceased | {"partner": {"living": True}, "children": [*children, *last]}
    tree = Path("family-tree.json")
    tree.write_text(json.dumps({"families": [{"id": "a", "title": "A", "root": person}]}))
    return tree


@pytest.mark.parametrize("field", ["en", "ta", "born", "died", "gender", "photo"])
def test_a_living_person_with_a_private_field_fails(field: str) -> None:
    tree = _family({"living": True, field: "x"})
    assert living_problems(tree) == [f"a/children[0]: a living person carries {field}"]


def test_a_living_person_deep_in_the_tree_is_checked_too() -> None:
    grandchild = {"living": True, "partner": {"living": True, "gender": "woman"}}
    tree = _family({"living": True, "children": [grandchild]})
    assert living_problems(tree) == [
        "a/children[0]/children[0]/partner: a living person carries gender"
    ]


def test_a_living_person_with_a_field_outside_the_list_fails() -> None:
    tree = _family({"living": True, "nickname": "x"})
    assert living_problems(tree) == ["a/children[0]: a living person carries nickname"]


def test_the_creator_carries_a_name_but_no_partner_children_or_private_field() -> None:
    assert living_problems(_family()) == []
    for field in ("partner", "children", "born", "died", "gender", "photo"):
        value = {"living": True} if field == "partner" else [] if field == "children" else "x"
        tree = _family(creator=CREATOR | {field: value})
        assert living_problems(tree) == [f"a/children[0]: a living person carries {field}"]


def test_the_tree_has_exactly_one_creator() -> None:
    assert living_problems(_family(CREATOR)) == ["the tree has 2 creators, not exactly one"]
    assert living_problems(_family(creator=None)) == ["the tree has 0 creators, not exactly one"]


def _families(*families: Entry) -> Path:
    tree = Path("family-tree.json")
    tree.write_text(json.dumps({"families": list(families)}))
    return tree


def test_the_tree_holds_only_the_blood_families() -> None:
    assert family_problems(TREE) == []


def test_a_family_of_counts_fails() -> None:
    root = {"living": True}
    groups: Entry = {"id": "other", "title": "Other", "groups": [{"label": "x", "count": 1}]}
    assert family_problems(_families({"id": "vahuran", "title": "V", "root": root}, groups)) == [
        "other: not one of the blood families",
        "other: has no root person",
        "other: carries groups",
    ]


def test_an_unknown_family_fails_even_with_a_root() -> None:
    tree = _families({"id": "other", "title": "O", "root": {"living": True}})
    assert family_problems(tree) == ["other: not one of the blood families"]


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
    return isinstance(value, int) and not isinstance(value, bool) and 1000 <= value <= 9999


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


def test_the_tree_holds_years_only() -> None:
    assert deceased_problems(TREE) == []
    assert year_problems(TREE) == []
    assert date_problems(TREE) == []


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
    tree = _family({"living": True, "born": None, "actualBorn": "1990"})
    assert year_problems(tree) == [
        "a/children[0]: born is not a four-digit year",
        "a/children[0]: actualBorn is not a four-digit year",
    ]


@pytest.mark.parametrize("text", ["12 March 1990", "1990-03-12", "7 \u0bae\u0bc7 1985"])
def test_a_full_date_in_any_text_fails(text: str) -> None:
    assert date_problems(_dead(en=f"Example {text}")) == [".families[0].root.en: a full date"]
    assert date_problems(_dead(**{text: 1})) == [f".families[0].root.{text}: a full date"]
