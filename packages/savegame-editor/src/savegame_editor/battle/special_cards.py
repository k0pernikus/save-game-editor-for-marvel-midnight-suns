import json
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from functools import cache
from importlib.resources import files

from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.inventory.object_table import InventoryError

MISSION = "Mission card"
FIGHTERS: Mapping[str, str] = {
    "Charlie": "Character_HR_CHRL",
}
WITHOUT_PATH = AssetPath("")


@dataclass(frozen=True, slots=True)
class SpecialCard:
    title: str
    owner: str
    effect: str
    path: AssetPath = WITHOUT_PATH
    heroism_cost: str = ""
    heroism_gain: str = ""

    @property
    def can_be_added(self) -> bool:
        return bool(self.path)

    @property
    def fighter(self) -> str:
        return FIGHTERS[self.owner]

    def is_offered_to(self, fighters: Collection[str]) -> bool:
        return self.belongs_to_the_mission or self.fighter in fighters

    @property
    def belongs_to_the_mission(self) -> bool:
        return self.owner == MISSION


def _special_card(entry: object) -> SpecialCard:
    match entry:
        case {
            "title": str(title),
            "owner": str(owner),
            "effect": str(effect),
            "path": str(path),
            "heroism_cost": int(cost),
            "heroism_gain": int(gain),
        }:
            return SpecialCard(
                title=title,
                owner=owner,
                effect=effect,
                path=AssetPath(path),
                heroism_cost=str(cost),
                heroism_gain=str(gain),
            )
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


def addable_cards(fighters: Collection[str]) -> tuple[SpecialCard, ...]:
    known = [card for card in read_special_cards().values() if card.can_be_added]
    cards = [card for card in known if card.is_offered_to(fighters)]

    return tuple(sorted(cards, key=lambda card: (card.owner != MISSION, card.title)))
