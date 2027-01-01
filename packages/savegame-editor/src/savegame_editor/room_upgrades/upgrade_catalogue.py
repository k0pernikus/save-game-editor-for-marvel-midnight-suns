import json
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from typing import Literal

from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.inventory.object_table import InventoryError

type UpgradeRoom = Literal["Hunter's Quarters", "Forge", "War Room", "Yard"]
type ColoredPiece = Literal["Bed", "Curtains"]
ROOMS: Mapping[str, UpgradeRoom] = {
    "Hunter's Quarters": "Hunter's Quarters",
    "Forge": "Forge",
    "War Room": "War Room",
    "Yard": "Yard",
}
PIECES: Mapping[str, ColoredPiece] = {
    "Bed": "Bed",
    "Curtains": "Curtains",
}


@dataclass(frozen=True, slots=True)
class Upgrade:
    room: UpgradeRoom
    group: str
    title: str
    effect: str
    path: AssetPath
    unlock: AssetPath
    needs: tuple[AssetPath, ...]


@dataclass(frozen=True, slots=True)
class RoomColor:
    piece: ColoredPiece
    title: str
    path: AssetPath


@dataclass(frozen=True, slots=True)
class UpgradeCatalogue:
    upgrades: tuple[Upgrade, ...]
    colors: tuple[RoomColor, ...]


def _upgrade(entry: object) -> Upgrade:
    match entry:
        case {
            "room": str(room),
            "group": str(group),
            "title": str(title),
            "effect": str(effect),
            "path": str(path),
            "unlock": str(unlock),
            "needs": list(needs),
        }:
            return Upgrade(
                room=ROOMS[room],
                group=group,
                title=title,
                effect=effect,
                path=AssetPath(path),
                unlock=AssetPath(unlock),
                needs=tuple(AssetPath(str(needed)) for needed in needs),
            )
        case _:
            raise InventoryError("the list of room upgrades has a damaged entry")


def _color(entry: object) -> RoomColor:
    match entry:
        case {
            "piece": str(piece),
            "title": str(title),
            "path": str(path),
        }:
            return RoomColor(piece=PIECES[piece], title=title, path=AssetPath(path))
        case _:
            raise InventoryError("the list of room colors has a damaged entry")


@cache
def read_upgrades() -> UpgradeCatalogue:
    source = files("savegame_editor.room_upgrades") / "examples" / "upgrades.json"
    match json.loads(source.read_text(encoding="utf-8")):
        case {"upgrades": list(upgrades), "colors": list(colors)}:
            return UpgradeCatalogue(
                upgrades=tuple(_upgrade(entry) for entry in upgrades),
                colors=tuple(_color(entry) for entry in colors),
            )
        case _:
            raise InventoryError("the list of room upgrades is damaged")
