"""The public family tree's data: the living stay private, and the photos agree with the tree.

A living person is {"living": true} and nothing that tells who they are: no name, Tamil name,
years, gender or photo, only the fields in LIVING_FIELDS. The one exception is the keeper of the
tree, who carries a name in each language and no partner or children on the public tree, and
there is exactly one keeper. This guards the family's privacy, so a field not on the list fails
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

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "site" / "src" / "data" / "family-tree.json"
PHOTOS = ROOT / "site" / "src" / "assets" / "photos"
# A living person's only fields: the line down to the keeper, the keeper mark, the count of their
# own family, a partner, children, and the family a partner comes from. The keeper adds a name,
# and has no partner or children on the public tree.
LIVING_FIELDS = frozenset({"living", "line", "keeper", "family", "partner", "children", "from"})
KEEPER_FIELDS = (LIVING_FIELDS - {"partner", "children"}) | {"en", "ta"}
# The blood families of the keeper's line; a new one is added here, in review.
BLOOD_FAMILIES = frozenset({"vahuran", "chinnathambi"})

type Entry = dict[str, object]
KEEPER: Entry = {"living": True, "keeper": True, "en": "K", "ta": "K"}  # for the tests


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
    """Each living person who carries more than the list allows, and a keeper count not 1."""
    found = []
    keepers = 0
    for where, person in _everyone(tree):
        if person.get("living") is not True:
            continue
        keeper = person.get("keeper") is True
        keepers += keeper
        allowed = KEEPER_FIELDS if keeper else LIVING_FIELDS
        found += [
            f"{where}: a living person carries {field}" for field in person if field not in allowed
        ]
    if keepers != 1:
        found.append(f"the tree has {keepers} keepers, not exactly one")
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


def _family(*children: Entry, keeper: Entry | None = KEEPER) -> Path:
    """A one-family tree in the throwaway folder: a deceased man, his living wife, the children."""
    deceased = {"en": None, "ta": None, "gender": "man", "born": None, "died": None, "photo": None}
    last = [] if keeper is None else [keeper]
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


def test_the_keeper_carries_a_name_but_no_partner_children_or_private_field() -> None:
    assert living_problems(_family()) == []
    for field in ("partner", "children", "born", "died", "gender", "photo"):
        value = {"living": True} if field == "partner" else [] if field == "children" else "x"
        tree = _family(keeper=KEEPER | {field: value})
        assert living_problems(tree) == [f"a/children[0]: a living person carries {field}"]


def test_the_tree_has_exactly_one_keeper() -> None:
    assert living_problems(_family(KEEPER)) == ["the tree has 2 keepers, not exactly one"]
    assert living_problems(_family(keeper=None)) == ["the tree has 0 keepers, not exactly one"]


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
