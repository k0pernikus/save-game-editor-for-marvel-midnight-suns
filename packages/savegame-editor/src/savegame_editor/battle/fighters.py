from collections.abc import Iterator, Mapping

from savegame_editor.battle.battle_values import (
    NO_HEROISM,
    BattleValues,
    Fighter,
    WantedValues,
)
from savegame_editor.battle.group_resources import heroism_edits, heroism_in
from savegame_editor.battle.unit_stats import (
    BLOCK,
    HEALTH,
    STATS_FIELD,
    block_entry,
    health_entry,
    number_in,
    stat_entries,
    stats_property,
)
from savegame_editor.containers.history_edits import applied
from savegame_editor.containers.kits import PLAYER, HeroName, ObjectId
from savegame_editor.containers.object_fields import field_edits, newest_versions
from savegame_editor.containers.object_ids import ids_in
from savegame_editor.containers.object_versions import (
    ObjectVersion,
    latest_fields,
    object_versions,
)
from savegame_editor.containers.roster import HERO_LABELS
from savegame_editor.foundation.text_cut import cut_last
from savegame_editor.unreal_format.byte_reader import Reader

GROUP_CLASS = "/Script/CodaGame.GameState_CodaInitiativeGroup"
UNIT_CLASS = "/Script/CodaGame.GameState_CodaUnit"


def _ids(fields: Mapping[str, bytes], name: str) -> tuple[ObjectId, ...]:
    return tuple(found.number for found in ids_in(fields.get(name, b"")))


def group_of(history: bytes, deck: ObjectId) -> ObjectId:
    return next(
        number
        for number, group in latest_fields(history, GROUP_CLASS).items()
        if deck in _ids(group.values, "AbilityDeckID")
    )


def fighters(history: bytes, deck: ObjectId) -> Mapping[str, ObjectId]:
    units = latest_fields(history, UNIT_CLASS)
    group = latest_fields(history, GROUP_CLASS)[group_of(history, deck)]

    return {
        cut_last(
            Reader(units[member].values["MyTemplate"], 0).object_path(), "."
        ).after: member
        for member in _ids(group.values, "GroupMemberIDs")
        if member in units and "bRemoved" not in units[member].values
    }


def fighter_name(template: str) -> str:
    if template.startswith(PLAYER):
        return HERO_LABELS[PLAYER]

    return HERO_LABELS.get(HeroName(template), cut_last(template, "_").after)


def _own_entries(history: bytes, version: ObjectVersion) -> Mapping[bytes, bytes]:
    for found in version.fields:
        if found.name == STATS_FIELD:
            return stat_entries(history[found.value_offset : found.end])

    return {}


def _latest_entries(history: bytes, unit: ObjectId) -> Mapping[bytes, bytes]:
    latest: dict[bytes, bytes] = {}
    for version in object_versions(history, (UNIT_CLASS,)):
        if version.object_id == unit:
            latest |= _own_entries(history, version)

    return latest


def _fighter(history: bytes, template: str, unit: ObjectId) -> Fighter:
    entries = _latest_entries(history, unit)

    return Fighter(
        object_id=unit,
        name=fighter_name(template),
        health=number_in(entries[HEALTH], "CurrentValue"),
        most_health=number_in(entries[HEALTH], "MaxValue"),
        block=round(number_in(entries[BLOCK], "CurrentValue")),
    )


def _heroism(history: bytes, group: ObjectId) -> Iterator[int]:
    for version in object_versions(history, (GROUP_CLASS,)):
        if version.object_id == group:
            yield from heroism_in(history, version)


def battle_values(history: bytes, deck: ObjectId) -> BattleValues:
    amounts = (NO_HEROISM, *_heroism(history, group_of(history, deck)))

    return BattleValues(
        heroism=amounts[-1],
        fighters=tuple(
            _fighter(history, template, unit)
            for template, unit in fighters(history, deck).items()
        ),
    )


def _with_heroism(history: bytes, wanted: WantedValues, deck: ObjectId) -> bytes:
    if wanted.current.heroism == wanted.recorded.heroism:
        return history

    version = newest_versions(history, (GROUP_CLASS,))[group_of(history, deck)]

    return applied(history, heroism_edits(history, version, wanted.current.heroism))


def _changed_entries(
    before: Fighter, now: Fighter, entries: Mapping[bytes, bytes]
) -> Mapping[bytes, bytes]:
    changed: dict[bytes, bytes] = {}
    if before.health != now.health:
        changed[HEALTH] = health_entry(entries[HEALTH], now.health)

    if before.block != now.block:
        changed[BLOCK] = block_entry(entries[BLOCK], now.block)

    return changed


def with_values(history: bytes, wanted: WantedValues, deck: ObjectId) -> bytes:
    edited = _with_heroism(history, wanted, deck)
    if not wanted.changed_fighters:
        return edited

    versions = newest_versions(edited, (UNIT_CLASS,))
    before = {fighter.object_id: fighter for fighter in wanted.recorded.fighters}
    edits = [
        edit
        for now in wanted.changed_fighters
        for edit in field_edits(
            edited,
            versions[now.object_id],
            {
                STATS_FIELD: stats_property(
                    {
                        **_own_entries(edited, versions[now.object_id]),
                        **_changed_entries(
                            before[now.object_id],
                            now,
                            _latest_entries(edited, now.object_id),
                        ),
                    }
                ),
            },
        )
    ]

    return applied(edited, edits)
