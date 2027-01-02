import json
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from typing import Literal

from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.inventory.object_table import InventoryError

type GearSlot = Literal["Collar", "Passive"]
GEAR_SLOTS: Mapping[str, GearSlot] = {
    "Collar": "Collar",
    "Passive": "Passive",
}


@dataclass(frozen=True, slots=True)
class HunterGear:
    slot: GearSlot
    title: str
    effect: str
    path: AssetPath


def _gear(entry: object) -> HunterGear:
    match entry:
        case {
            "slot": str(slot),
            "title": str(title),
            "effect": str(effect),
            "path": str(path),
        }:
            return HunterGear(
                slot=GEAR_SLOTS[slot], title=title, effect=effect, path=AssetPath(path)
            )
        case _:
            raise InventoryError("the list of the Hunter's gear has a damaged entry")


@cache
def read_hunter_gear() -> tuple[HunterGear, ...]:
    source = files("savegame_editor.hunter_gear") / "examples" / "hunter_gear.json"
    match json.loads(source.read_text(encoding="utf-8")):
        case {"gear": list(entries)}:
            return tuple(_gear(entry) for entry in entries)
        case _:
            raise InventoryError("the list of the Hunter's gear is damaged")
