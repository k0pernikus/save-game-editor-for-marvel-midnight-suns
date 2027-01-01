import json
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from typing import Literal

from savegame_editor.containers.kits import HeroName
from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.inventory.object_table import InventoryError

type Kind = Literal[
    "Suit",
    "Color",
    "Casual",
    "Swimwear",
    "Headgear",
    "Headgear color",
    "Collar",
    "Face",
    "Skin",
    "Eyes",
    "Eyebrows",
    "Hair",
    "Hair color",
    "Facial hair",
    "Eyeliner",
    "Eyeliner color",
    "Eyeshadow",
    "Eyeshadow color",
    "Lipstick",
    "Lipstick color",
    "Face sigil",
    "Face sigil color",
]
type Source = Literal["Findable", "Earned", "DLC", "Story"]
type Task = Literal[
    "", "2K account", "Research", "Balance", "Quest", "Collection", "Legendary"
]
TASKS: Mapping[str, Task] = {
    "": "",
    "2K account": "2K account",
    "Research": "Research",
    "Balance": "Balance",
    "Quest": "Quest",
    "Collection": "Collection",
    "Legendary": "Legendary",
}
KINDS: Mapping[str, Kind] = {
    "Suit": "Suit",
    "Color": "Color",
    "Casual": "Casual",
    "Swimwear": "Swimwear",
    "Headgear": "Headgear",
    "Headgear color": "Headgear color",
    "Collar": "Collar",
    "Face": "Face",
    "Skin": "Skin",
    "Eyes": "Eyes",
    "Eyebrows": "Eyebrows",
    "Hair": "Hair",
    "Hair color": "Hair color",
    "Facial hair": "Facial hair",
    "Eyeliner": "Eyeliner",
    "Eyeliner color": "Eyeliner color",
    "Eyeshadow": "Eyeshadow",
    "Eyeshadow color": "Eyeshadow color",
    "Lipstick": "Lipstick",
    "Lipstick color": "Lipstick color",
    "Face sigil": "Face sigil",
    "Face sigil color": "Face sigil color",
}
SOURCES: Mapping[str, Source] = {
    "Findable": "Findable",
    "Earned": "Earned",
    "DLC": "DLC",
    "Story": "Story",
}
WHOLE_HEAD = "_WholeHead"


@dataclass(frozen=True, slots=True)
class Weapon:
    slot: AssetPath
    path: AssetPath
    is_colored: bool


@dataclass(frozen=True, slots=True)
class Piece:
    hero: HeroName
    kind: Kind
    title: str
    path: AssetPath
    slot: AssetPath
    source: Source
    body: str = ""
    suits: tuple[AssetPath, ...] = ()
    weapons: tuple[Weapon, ...] = ()
    helmets: tuple[AssetPath, ...] = ()
    colors: tuple[AssetPath, ...] = ()
    costs_gloss: bool = False
    how: str = ""
    task: Task = ""

    @property
    def is_nothing(self) -> bool:
        return self.kind == "Headgear" and self.path.endswith("_None")

    @property
    def is_bare_head(self) -> bool:
        return self.is_nothing and self.slot.endswith(WHOLE_HEAD)


def _paths(entries: list[object]) -> tuple[AssetPath, ...]:
    return tuple(AssetPath(str(entry)) for entry in entries)


def _weapon(entry: object) -> Weapon:
    match entry:
        case {"slot": str(slot), "path": str(path), "is_colored": bool(is_colored)}:
            return Weapon(
                slot=AssetPath(slot), path=AssetPath(path), is_colored=is_colored
            )
        case _:
            raise InventoryError("the list of clothes has a damaged weapon")


def _piece(entry: object) -> Piece:
    match entry:
        case {
            "hero": str(hero),
            "kind": str(kind),
            "title": str(title),
            "path": str(path),
            "slot": str(slot),
            "source": str(source),
            "body": str(body),
            "suits": list(suits),
            "weapons": list(weapons),
            "helmets": list(helmets),
            "colors": list(colors),
            "costs_gloss": bool(costs_gloss),
            "how": str(how),
            "task": str(task),
        }:
            return Piece(
                hero=HeroName(hero),
                kind=KINDS[kind],
                title=title,
                path=AssetPath(path),
                slot=AssetPath(slot),
                source=SOURCES[source],
                body=body,
                suits=_paths(suits),
                weapons=tuple(_weapon(weapon) for weapon in weapons),
                helmets=_paths(helmets),
                colors=_paths(colors),
                costs_gloss=costs_gloss,
                how=how,
                task=TASKS[task],
            )
        case _:
            raise InventoryError("the list of clothes has a damaged entry")


@cache
def read_clothes() -> tuple[Piece, ...]:
    source = files("savegame_editor.wardrobe") / "examples" / "clothes.json"
    match json.loads(source.read_text(encoding="utf-8")):
        case {"pieces": list(pieces)}:
            return tuple(_piece(entry) for entry in pieces)
        case _:
            raise InventoryError("the list of clothes is damaged")
