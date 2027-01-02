import json
from dataclasses import dataclass
from functools import cache
from importlib.resources import files

from savegame_editor.foundation.text_cut import cut_last
from savegame_editor.inventory.object_table import InventoryError


@dataclass(frozen=True, slots=True)
class CombatBonus:
    title: str
    effect: str
    path: str
    group: str = ""
    choice: str = ""


WITHOUT_BONUS = CombatBonus(title="None", effect="", path="None")


def _combat_bonus(entry: object) -> CombatBonus:
    match entry:
        case {
            "title": str(title),
            "effect": str(effect),
            "path": str(path),
            "group": str(group),
            "choice": str(choice),
        }:
            return CombatBonus(
                title=title, effect=effect, path=path, group=group, choice=choice
            )
        case _:
            raise InventoryError("the list of combat bonuses has a damaged entry")


@cache
def read_combat_bonuses() -> tuple[CombatBonus, ...]:
    source = files("savegame_editor.hero_stats") / "examples" / "combat_bonuses.json"
    match json.loads(source.read_text(encoding="utf-8")):
        case {"combat_bonuses": list(entries)}:
            return tuple(_combat_bonus(entry) for entry in entries)
        case _:
            raise InventoryError("the list of combat bonuses is damaged")


def combat_bonus_at(path: str) -> CombatBonus:
    unlisted = CombatBonus(title=cut_last(path, ".").after, effect="", path=path)
    known = (WITHOUT_BONUS, *read_combat_bonuses())

    return next((bonus for bonus in known if bonus.path == path), unlisted)
