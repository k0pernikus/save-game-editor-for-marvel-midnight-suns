import json
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from importlib.resources import files

from savegame_editor.containers.kits import HeroName
from savegame_editor.containers.regions import RegionName
from savegame_editor.inventory.object_table import InventoryError


@dataclass(frozen=True, slots=True)
class Card:
    ability: str
    gear: str
    hero: HeroName
    kind: str
    rarity: int


@dataclass(frozen=True, slots=True)
class Operation:
    path: str
    region: RegionName


@dataclass(frozen=True, slots=True)
class Upgrades:
    paths: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Loot:
    cards: tuple[Card, ...]
    upgrades: Mapping[str, Upgrades]
    operations: tuple[Operation, ...]


def _card(entry: object) -> Card:
    match entry:
        case {
            "ability": str(ability),
            "gear": str(gear),
            "hero": str(hero),
            "kind": str(kind),
            "rarity": int(rarity),
        }:
            return Card(
                ability=ability,
                gear=gear,
                hero=HeroName(hero),
                kind=kind,
                rarity=rarity,
            )
        case _:
            raise InventoryError("the loot list of the editor has a damaged card")


def _operation(entry: object) -> Operation:
    match entry:
        case {"path": str(path), "region": str(region)}:
            return Operation(path=path, region=RegionName(region))
        case _:
            raise InventoryError("the loot list of the editor has a damaged operation")


@cache
def read_loot() -> Loot:
    source = files("savegame_editor.containers") / "examples" / "loot.json"
    match json.loads(source.read_text(encoding="utf-8")):
        case {
            "cards": list(cards),
            "upgrades": dict(upgrades),
            "operations": list(operations),
        }:
            return Loot(
                cards=tuple(_card(entry) for entry in cards),
                upgrades={
                    kind: Upgrades(paths=tuple(paths))
                    for kind, paths in upgrades.items()
                },
                operations=tuple(_operation(entry) for entry in operations),
            )
        case _:
            raise InventoryError("the loot list of the editor is damaged")
