from dataclasses import dataclass

from savegame_editor.hero_stats.combat_bonuses import (
    WITHOUT_BONUS,
    CombatBonus,
    read_combat_bonuses,
)


@dataclass(frozen=True, slots=True)
class BonusOption:
    label: str
    bonus: CombatBonus


@dataclass(frozen=True, slots=True)
class BonusGroup:
    label: str
    options: tuple[BonusOption, ...]

    @property
    def has_choices(self) -> bool:
        return len(self.options) > 1


def bonus_label(bonus: CombatBonus) -> str:
    if not bonus.effect:
        return bonus.title

    return f"{bonus.title}: {bonus.effect}"


def _group_label(bonus: CombatBonus) -> str:
    if not bonus.group:
        return bonus_label(bonus)

    return f"{bonus.title}: {bonus.group}"


def bonus_menu(recorded: CombatBonus) -> tuple[BonusGroup, ...]:
    bonuses = dict.fromkeys((WITHOUT_BONUS, *read_combat_bonuses(), recorded))
    labels = dict.fromkeys(_group_label(bonus) for bonus in bonuses)

    return tuple(
        BonusGroup(
            label=label,
            options=tuple(
                BonusOption(label=bonus.choice or label, bonus=bonus)
                for bonus in bonuses
                if _group_label(bonus) == label
            ),
        )
        for label in labels
    )
