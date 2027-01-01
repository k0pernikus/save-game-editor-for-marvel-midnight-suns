from collections.abc import Mapping
from dataclasses import dataclass
from itertools import combinations

from savegame_editor.battle.battle_values import BattleValues
from savegame_editor.containers.kits import ObjectId

COMBO = "Ability_HR_ComboBase"
COMBO_TITLE = "Hero Combo"
COMBO_EFFECT = "Exhaust."


@dataclass(frozen=True, slots=True)
class HeroCombo:
    card: ObjectId
    first: ObjectId
    second: ObjectId

    @property
    def heroes(self) -> frozenset[ObjectId]:
        return frozenset((self.first, self.second))


def combo_text(combo: HeroCombo, values: BattleValues) -> str:
    names: Mapping[ObjectId, str] = {
        fighter.object_id: fighter.name for fighter in values.fighters
    }

    return " + ".join(names.get(number, "?") for number in (combo.first, combo.second))


def possible_combos(recorded: HeroCombo, values: BattleValues) -> tuple[HeroCombo, ...]:
    able = [
        fighter.object_id
        for fighter in values.fighters
        if not fighter.is_knocked_out or fighter.object_id in recorded.heroes
    ]
    others = [
        HeroCombo(card=recorded.card, first=first, second=second)
        for first, second in combinations(able, 2)
    ]

    return (
        recorded,
        *(combo for combo in others if combo.heroes != recorded.heroes),
    )
