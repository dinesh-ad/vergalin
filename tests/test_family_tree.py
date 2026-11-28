"""The public family tree's data: every person has a role, and the photos agree with it.

A person's "photo" is the switch: null keeps the photo private, "<id>.jpg" shows that file from
site/src/assets/photos/. Anything committed to this public repository is public even if no page
shows it, so a photo no person names must not be there, and a named photo must be there.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "site" / "src" / "data" / "family-tree.json"
PHOTOS = ROOT / "site" / "src" / "assets" / "photos"


def _people(tree: Path) -> list[dict[str, object]]:
    data = json.loads(tree.read_text(encoding="utf-8"))
    return [person for generation in data["generations"] for person in generation["people"]]


def photo_problems(tree: Path, photos: Path) -> list[str]:
    named = {str(p["photo"]) for p in _people(tree) if p["photo"] is not None}
    present = {f.name for f in photos.iterdir() if f.is_file()} if photos.is_dir() else set()
    return [
        f"{name}: no person shows it, so it must not be here" for name in sorted(present - named)
    ] + [f"{name}: a person shows it, but it is not here" for name in sorted(named - present)]


def _tree(folder: Path, photo: str | None) -> Path:
    person = {"id": "a01", "en": None, "ta": None, "gender": "man", "role": "partner"}
    tree = folder / "family-tree.json"
    tree.write_text(json.dumps({"generations": [{"people": [person | {"photo": photo}]}]}))
    return tree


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


def test_every_person_has_a_gender_and_a_role() -> None:
    for person in _people(TREE):
        assert person["gender"] in {"man", "woman"}, person["id"]
        assert person["role"] in {"partner", "child"}, person["id"]


def test_generations_are_counted_by_position_not_named() -> None:
    data = json.loads(TREE.read_text(encoding="utf-8"))
    assert all("key" not in generation for generation in data["generations"])
