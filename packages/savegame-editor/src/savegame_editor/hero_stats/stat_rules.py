import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from functools import cache
from importlib.resources import files
from typing import Literal

from savegame_editor.containers.kits import PLAYER, HeroName, ObjectId
from savegame_editor.hero_stats.combat_bonuses import CombatBonus
from savegame_editor.inventory.object_table import InventoryError

StatName = Literal[
    "HP",
    "Attack",
    "Crit",
    "CritDamage",
    "Fortitude",
    "Power",
    "Strength",
    "Resilience",
    "Willpower",
]
BalanceSide = Literal["Dark", "Balanced", "Light"]
HIGHEST_LEVEL = 25
HIGHEST_STAT = 999
MOST_BALANCE = 200
FIRST_LEANING = 20
NO_BALANCE = sentinel("NO_BALANCE")
NO_FRIENDSHIP = sentinel("NO_FRIENDSHIP")
POINTS_TO_THE_NEXT_LEVEL = (15, 20, 25, 25, 30, 10)
CLOSEST_FRIENDSHIP = len(POINTS_TO_THE_NEXT_LEVEL) - 1


@dataclass(frozen=True, slots=True)
class Stat:
    name: StatName
    label: str
    start: int = 0
    highest: int = HIGHEST_STAT


STATS = (
    Stat(name="HP", label="Health"),
    Stat(name="Attack", label="Offense"),
    Stat(name="Crit", label="Critical Chance", start=25, highest=100),
    Stat(name="CritDamage", label="Critical Damage", start=50),
    Stat(name="Fortitude", label="Fortitude"),
    Stat(name="Power", label="Power"),
    Stat(name="Strength", label="Strength"),
    Stat(name="Resilience", label="Resilience"),
    Stat(name="Willpower", label="Willpower"),
)


@dataclass(frozen=True, slots=True)
class HeroFactors:
    health: float
    offense: float


@dataclass(frozen=True, slots=True)
class StatTables:
    health: tuple[float, ...]
    offense: tuple[float, ...]
    experience: tuple[int, ...]
    hunter_experience: tuple[int, ...]
    heroes: Mapping[HeroName, HeroFactors]


@dataclass(frozen=True, slots=True)
class Balance:
    object_id: ObjectId
    value: int


@dataclass(frozen=True, slots=True)
class Friendship:
    object_id: ObjectId
    level: int
    points: int


@dataclass(frozen=True, slots=True)
class HeroStats:
    hero: HeroName
    object_id: ObjectId
    level: int
    experience: int
    bonuses: Mapping[StatName, int]
    balance: Balance | NO_BALANCE
    friendship: Friendship | NO_FRIENDSHIP
    combat_bonus: CombatBonus


def _factors(entry: object) -> HeroFactors:
    match entry:
        case {
            "health": int() | float() as health,
            "offense": int() | float() as offense,
        }:
            return HeroFactors(health=float(health), offense=float(offense))
        case _:
            raise InventoryError("the stat list has a damaged hero")


@cache
def read_tables() -> StatTables:
    source = files("savegame_editor.hero_stats") / "examples" / "stats.json"
    match json.loads(source.read_text(encoding="utf-8")):
        case {
            "health": list(health),
            "offense": list(offense),
            "experience": list(experience),
            "hunter_experience": list(hunter_experience),
            "heroes": dict(heroes),
        }:
            return StatTables(
                health=tuple(health),
                offense=tuple(offense),
                experience=tuple(experience),
                hunter_experience=tuple(hunter_experience),
                heroes={
                    HeroName(hero): _factors(entry) for hero, entry in heroes.items()
                },
            )
        case _:
            raise InventoryError("the stat list of the editor is damaged")


def _at_level(values: Sequence[float], level: int) -> float:
    return values[min(max(level, 1), len(values)) - 1]


def _rounded(value: float) -> int:
    return int(value + 0.5)


def lowest_value(stats: HeroStats, stat: Stat) -> int:
    tables = read_tables()
    factors = tables.heroes[stats.hero]
    match stat.name:
        case "HP":
            return _rounded(_at_level(tables.health, stats.level) * factors.health)
        case "Attack":
            return _rounded(_at_level(tables.offense, stats.level) * factors.offense)
        case _:
            return stat.start


def shown_value(stats: HeroStats, stat: Stat) -> int:
    return lowest_value(stats, stat) + stats.bonuses.get(stat.name, 0)


def with_shown_value(stats: HeroStats, stat: Stat, value: int) -> HeroStats:
    bonus = max(min(value, stat.highest) - lowest_value(stats, stat), 0)
    if bonus == stats.bonuses.get(stat.name, 0):
        return stats

    return replace(
        stats,
        bonuses=dict(stats.bonuses)
        | {
            stat.name: bonus,
        },
    )


def experience_at(hero: HeroName, level: int) -> int:
    tables = read_tables()
    if hero == PLAYER:
        return tables.hunter_experience[level - 1]

    return tables.experience[level - 1]


def highest_level(recorded: HeroStats) -> int:
    return max(HIGHEST_LEVEL, recorded.level)


def with_level(recorded: HeroStats, stats: HeroStats, level: int) -> HeroStats:
    wanted = min(max(level, 1), highest_level(recorded))
    if wanted == recorded.level:
        return replace(stats, level=wanted, experience=recorded.experience)

    return replace(stats, level=wanted, experience=experience_at(stats.hero, wanted))


def with_balance(stats: HeroStats, value: int) -> HeroStats:
    if stats.balance is NO_BALANCE:
        return stats

    wanted = min(max(value, -MOST_BALANCE), MOST_BALANCE)

    return replace(stats, balance=replace(stats.balance, value=wanted))


def points_needed(level: int) -> int:
    return POINTS_TO_THE_NEXT_LEVEL[min(max(level, 0), CLOSEST_FRIENDSHIP)]


def with_friendship(
    recorded: HeroStats, stats: HeroStats, level: int, points: int
) -> HeroStats:
    if stats.friendship is NO_FRIENDSHIP or recorded.friendship is NO_FRIENDSHIP:
        return stats

    wanted = min(max(level, 0), CLOSEST_FRIENDSHIP)
    earned = recorded.friendship.points if wanted == recorded.friendship.level else 0
    most = max(points_needed(wanted), earned)
    friendship = replace(
        stats.friendship, level=wanted, points=min(max(points, 0), most)
    )

    return replace(stats, friendship=friendship)


def balance_side(value: int) -> BalanceSide:
    if value <= -FIRST_LEANING:
        return "Dark"

    if value >= FIRST_LEANING:
        return "Light"

    return "Balanced"


@dataclass(frozen=True, slots=True)
class WantedStats:
    recorded: HeroStats
    current: HeroStats

    @property
    def changed_bonuses(self) -> Mapping[StatName, int]:
        return {
            name: bonus
            for name, bonus in self.current.bonuses.items()
            if bonus != self.recorded.bonuses.get(name, 0)
        }

    @property
    def is_level_changed(self) -> bool:
        return self.current.level != self.recorded.level

    @property
    def is_balance_changed(self) -> bool:
        return self.current.balance != self.recorded.balance

    @property
    def is_friendship_changed(self) -> bool:
        return self.current.friendship != self.recorded.friendship

    @property
    def is_combat_bonus_changed(self) -> bool:
        return self.current.combat_bonus != self.recorded.combat_bonus

    @property
    def change_count(self) -> int:
        others = (
            self.is_level_changed,
            self.is_balance_changed,
            self.is_friendship_changed,
            self.is_combat_bonus_changed,
        )

        return len(self.changed_bonuses) + sum(others)
