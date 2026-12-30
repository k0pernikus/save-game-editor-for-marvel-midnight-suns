import json
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from importlib.resources import files

from savegame_editor.containers.kits import HeroName
from savegame_editor.inventory.object_table import InventoryError


@dataclass(frozen=True, slots=True)
class Card:
    ability: str
    gear: str
    hero: HeroName
    kind: str
    rarity: int


@dataclass(frozen=True, slots=True)
class Upgrades:
    paths: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Loot:
    cards: tuple[Card, ...]
    upgrades: Mapping[str, Upgrades]
    operations: tuple[str, ...]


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
                operations=tuple(operations),
            )
        case _:
            raise InventoryError("the loot list of the editor is damaged")
