import json
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from importlib.resources import files

from savegame_editor.inventory.object_table import InventoryError


@dataclass(frozen=True, slots=True)
class SpecialCard:
    title: str
    owner: str
    effect: str


def _special_card(entry: object) -> SpecialCard:
    match entry:
        case {"title": str(title), "owner": str(owner), "effect": str(effect)}:
            return SpecialCard(title=title, owner=owner, effect=effect)
        case _:
            raise InventoryError("the list of special cards has a damaged entry")


@cache
def read_special_cards() -> Mapping[str, SpecialCard]:
    source = files("savegame_editor.battle") / "examples" / "special_cards.json"
    match json.loads(source.read_text(encoding="utf-8")):
        case {"cards": dict(cards)}:
            return {ability: _special_card(entry) for ability, entry in cards.items()}
        case _:
            raise InventoryError("the list of special cards is damaged")
