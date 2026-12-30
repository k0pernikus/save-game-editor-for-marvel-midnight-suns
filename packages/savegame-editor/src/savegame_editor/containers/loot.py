import json
from dataclasses import dataclass
from functools import cache
from importlib.resources import files

from savegame_editor.containers.kits import HeroName
from savegame_editor.containers.regions import RegionName
from savegame_editor.foundation.text_cut import cut_last
from savegame_editor.inventory.object_table import InventoryError


@dataclass(frozen=True, slots=True)
class Operation:
    path: str
    region: RegionName
    heroes: frozenset[HeroName]
    met: frozenset[HeroName]
    dlc_heroes: frozenset[HeroName]
    after: frozenset[str]
    quests: frozenset[str]
    repeats: bool

    @property
    def name(self) -> str:
        return cut_last(self.path, ".").after


@dataclass(frozen=True, slots=True)
class Loot:
    operations: tuple[Operation, ...]


def _operation(entry: object) -> Operation:
    match entry:
        case {
            "path": str(path),
            "region": str(region),
            "heroes": list(heroes),
            "met": list(met),
            "dlc_heroes": list(dlc_heroes),
            "after": list(after),
            "quests": list(quests),
            "repeats": bool(repeats),
        }:
            return Operation(
                path=path,
                region=RegionName(region),
                heroes=frozenset(heroes),
                met=frozenset(met),
                dlc_heroes=frozenset(dlc_heroes),
                after=frozenset(after),
                quests=frozenset(quests),
                repeats=repeats,
            )
        case _:
            raise InventoryError("the loot list of the editor has a damaged operation")


@cache
def read_loot() -> Loot:
    source = files("savegame_editor.containers") / "examples" / "loot.json"
    match json.loads(source.read_text(encoding="utf-8")):
        case {
            "operations": list(operations),
        }:
            return Loot(
                operations=tuple(_operation(entry) for entry in operations),
            )
        case _:
            raise InventoryError("the loot list of the editor is damaged")
