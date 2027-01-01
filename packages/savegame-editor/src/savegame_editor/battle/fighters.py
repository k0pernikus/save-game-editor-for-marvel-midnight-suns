from collections.abc import Mapping

from savegame_editor.battle.battle_values import (
    BattleValues,
    Count,
    Fighter,
    WantedValues,
)
from savegame_editor.battle.group_resources import (
    ENERGY,
    EXTRA_REDRAWS_FIELD,
    HEROISM,
    MOVES_FIELD,
    REDRAWS_FIELD,
    amount_edits,
    amounts_in,
)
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
    LatestFields,
    ObjectVersion,
    latest_fields,
    object_versions,
)
from savegame_editor.containers.roster import HERO_LABELS
from savegame_editor.foundation.text_cut import cut_last
from savegame_editor.unreal_format.byte_reader import Reader
from savegame_editor.unreal_format.property_bytes import number_property

GROUP_CLASS = "/Script/CodaGame.GameState_CodaInitiativeGroup"
UNIT_CLASS = "/Script/CodaGame.GameState_CodaUnit"
RESOURCES: Mapping[Count, int] = {
    "Heroism": HEROISM,
    "Card plays": ENERGY,
}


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


def _resource(history: bytes, group: ObjectId, resource: int) -> int:
    latest = 0
    for version in object_versions(history, (GROUP_CLASS,)):
        if version.object_id == group:
            latest = next(amounts_in(history, version, resource), latest)

    return latest


def _number(fields: LatestFields, name: str) -> int:
    if name not in fields.values:
        return 0

    return Reader(fields.values[name], 0).int32()


def _counts(history: bytes, group: ObjectId) -> Mapping[Count, int]:
    fields = latest_fields(history, GROUP_CLASS)[group]
    redraws = _number(fields, REDRAWS_FIELD) + _number(fields, EXTRA_REDRAWS_FIELD)

    return {
        "Heroism": _resource(history, group, HEROISM),
        "Card plays": _resource(history, group, ENERGY),
        "Moves": _number(fields, MOVES_FIELD),
        "Redraws": redraws,
    }


def battle_values(history: bytes, deck: ObjectId) -> BattleValues:
    return BattleValues(
        counts=_counts(history, group_of(history, deck)),
        fighters=tuple(
            _fighter(history, template, unit)
            for template, unit in fighters(history, deck).items()
        ),
    )


def _redraw_fields(fields: LatestFields, redraws: int) -> Mapping[str, int]:
    extra = min(_number(fields, EXTRA_REDRAWS_FIELD), redraws)

    return {
        REDRAWS_FIELD: redraws - extra,
        EXTRA_REDRAWS_FIELD: extra,
    }


def _with_numbers(
    history: bytes, group: ObjectId, changed: Mapping[Count, int]
) -> bytes:
    fields = latest_fields(history, GROUP_CLASS)[group]
    numbers: dict[str, int] = {}
    if "Moves" in changed:
        numbers[MOVES_FIELD] = changed["Moves"]

    if "Redraws" in changed:
        numbers |= _redraw_fields(fields, changed["Redraws"])

    wanted = {name: number_property(name, value) for name, value in numbers.items()}
    version = newest_versions(history, (GROUP_CLASS,))[group]

    return applied(history, field_edits(history, version, wanted))


def _with_counts(history: bytes, wanted: WantedValues, deck: ObjectId) -> bytes:
    before = wanted.recorded.counts
    changed = {
        count: amount
        for count, amount in wanted.current.counts.items()
        if before[count] != amount
    }
    if not changed:
        return history

    group = group_of(history, deck)
    edited = history
    for count, resource in RESOURCES.items():
        if count in changed:
            version = newest_versions(edited, (GROUP_CLASS,))[group]
            edited = applied(
                edited, amount_edits(edited, version, resource, changed[count])
            )

    return _with_numbers(edited, group, changed)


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
    edited = _with_counts(history, wanted, deck)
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
