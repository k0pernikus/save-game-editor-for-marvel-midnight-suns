import json
from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from typing import Literal

from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.inventory.object_table import InventoryError

type ProjectState = Literal["open", "running", "finished"]


@dataclass(frozen=True, slots=True)
class Research:
    name: str
    title: str
    unlock: AssetPath
    gives: str


@dataclass(frozen=True, slots=True)
class Project:
    research: Research
    state: ProjectState

    @property
    def can_be_finished(self) -> bool:
        return self.state == "open" and bool(self.research.unlock)


def _research(entry: object) -> Research:
    match entry:
        case {
            "name": str(name),
            "title": str(title),
            "unlock": str(unlock),
            "gives": str(gives),
        }:
            return Research(
                name=name, title=title, unlock=AssetPath(unlock), gives=gives
            )
        case _:
            raise InventoryError("the list of research projects has a damaged entry")


@cache
def read_research() -> tuple[Research, ...]:
    source = files("savegame_editor.room_upgrades") / "examples" / "research.json"
    match json.loads(source.read_text(encoding="utf-8")):
        case {"research": list(entries)}:
            return tuple(_research(entry) for entry in entries)
        case _:
            raise InventoryError("the list of research projects is damaged")
