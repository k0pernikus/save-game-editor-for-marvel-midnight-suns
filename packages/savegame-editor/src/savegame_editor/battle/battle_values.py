from dataclasses import dataclass, replace

from savegame_editor.containers.kits import ObjectId

NO_HEROISM = 0
MOST_HEROISM = 10
MOST_BLOCK = 999
FULL_HEALTH = 100
LEAST_HEALTH = 1


@dataclass(frozen=True, slots=True)
class Fighter:
    object_id: ObjectId
    name: str
    health: float
    most_health: float
    block: int

    @property
    def percent(self) -> int:
        return round(FULL_HEALTH * self.health / self.most_health)

    @property
    def is_knocked_out(self) -> bool:
        return self.health <= 0


@dataclass(frozen=True, slots=True)
class BattleValues:
    heroism: int = 0
    fighters: tuple[Fighter, ...] = ()


@dataclass(frozen=True, slots=True)
class ChangedValue:
    what: str
    before: str
    after: str


@dataclass(frozen=True, slots=True)
class WantedValues:
    recorded: BattleValues = BattleValues()
    current: BattleValues = BattleValues()

    @property
    def changed_fighters(self) -> tuple[Fighter, ...]:
        return tuple(
            now for now in self.current.fighters if now not in self.recorded.fighters
        )

    @property
    def changes(self) -> tuple[ChangedValue, ...]:
        before = {fighter.object_id: fighter for fighter in self.recorded.fighters}
        changed = [
            ChangedValue(
                what="Heroism",
                before=str(self.recorded.heroism),
                after=str(self.current.heroism),
            ),
        ]
        for now in self.current.fighters:
            old = before[now.object_id]
            changed += [
                ChangedValue(
                    what=f"{now.name}, Health",
                    before=f"{old.percent} %",
                    after=f"{now.percent} %",
                ),
                ChangedValue(
                    what=f"{now.name}, Block",
                    before=str(old.block),
                    after=str(now.block),
                ),
            ]

        return tuple(change for change in changed if change.before != change.after)


def opened_values(recorded: BattleValues) -> WantedValues:
    return WantedValues(recorded=recorded, current=recorded)


def with_heroism(wanted: WantedValues, heroism: int) -> WantedValues:
    return replace(
        wanted,
        current=replace(wanted.current, heroism=min(heroism, MOST_HEROISM)),
    )


def _with_fighter(wanted: WantedValues, changed: Fighter) -> WantedValues:
    fighters = tuple(
        changed if known.object_id == changed.object_id else known
        for known in wanted.current.fighters
    )

    return replace(wanted, current=replace(wanted.current, fighters=fighters))


def _recorded(wanted: WantedValues, number: ObjectId) -> Fighter:
    return next(
        fighter for fighter in wanted.recorded.fighters if fighter.object_id == number
    )


def with_health(wanted: WantedValues, fighter: Fighter, percent: int) -> WantedValues:
    before = _recorded(wanted, fighter.object_id)
    if before.is_knocked_out:
        return wanted

    if percent == before.percent:
        return _with_fighter(wanted, replace(fighter, health=before.health))

    allowed = min(max(percent, LEAST_HEALTH), FULL_HEALTH)
    health = max(round(fighter.most_health * allowed / FULL_HEALTH), 1)

    return _with_fighter(wanted, replace(fighter, health=float(health)))


def with_block(wanted: WantedValues, fighter: Fighter, block: int) -> WantedValues:
    if fighter.is_knocked_out:
        return wanted

    return _with_fighter(wanted, replace(fighter, block=min(block, MOST_BLOCK)))
