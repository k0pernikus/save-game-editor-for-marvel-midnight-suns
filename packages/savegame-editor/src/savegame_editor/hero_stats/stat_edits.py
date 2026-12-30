from collections.abc import Mapping, Sequence

from savegame_editor.containers.history_edits import Edit, applied
from savegame_editor.containers.joined_heroes import HERO_CLASS
from savegame_editor.containers.kits import ObjectId
from savegame_editor.containers.object_fields import field_edits, newest_versions
from savegame_editor.containers.object_versions import ObjectVersion
from savegame_editor.containers.roster import PLAYER_CLASS
from savegame_editor.hero_stats.owned_stats import (
    BALANCE_CLASS,
    BALANCE_FIELD,
    BONUS_FIELD,
    COMBAT_BONUS_FIELD,
    EXPERIENCE_FIELD,
    FRIENDSHIP_CLASS,
    FRIENDSHIP_LEVEL_FIELD,
    FRIENDSHIP_POINTS_FIELD,
    LEVEL_FIELD,
    bonus_key,
)
from savegame_editor.hero_stats.stat_rules import (
    NO_BALANCE,
    NO_FRIENDSHIP,
    HeroStats,
    WantedStats,
    balance_side,
)
from savegame_editor.inventory.asset_path import asset_in
from savegame_editor.unreal_format.byte_reader import int32_bytes
from savegame_editor.unreal_format.changed_map import (
    BY_CHOICE,
    changed_map_in,
    map_bytes,
    with_entries,
)
from savegame_editor.unreal_format.property_bytes import (
    number_property,
    object_property,
)

CATEGORIES = "/Game/Coda/Templates/Characters/Categories"


def _hero_fields(
    history: bytes, version: ObjectVersion, wanted: WantedStats
) -> Mapping[str, bytes]:
    fields: dict[str, bytes] = {}
    stats = wanted.current
    if wanted.is_level_changed:
        fields[LEVEL_FIELD] = number_property(LEVEL_FIELD, stats.level)
        fields[EXPERIENCE_FIELD] = number_property(EXPERIENCE_FIELD, stats.experience)

    if wanted.is_combat_bonus_changed:
        fields[COMBAT_BONUS_FIELD] = object_property(
            COMBAT_BONUS_FIELD, stats.combat_bonus.path
        )

    bonuses = {
        bonus_key(name): int32_bytes(bonus)
        for name, bonus in wanted.changed_bonuses.items()
    }
    if bonuses:
        current = changed_map_in(history, version.fields, BONUS_FIELD, BY_CHOICE)
        fields[BONUS_FIELD] = map_bytes(BONUS_FIELD, with_entries(current, bonuses))

    return fields


def _balance_edits(
    history: bytes, versions: Mapping[ObjectId, ObjectVersion], stats: HeroStats
) -> list[Edit]:
    if stats.balance is NO_BALANCE:
        return []

    value = stats.balance.value
    category = asset_in(CATEGORIES, asset=f"BalanceCategory_{balance_side(value)}")

    return field_edits(
        history,
        versions[stats.balance.object_id],
        {
            BALANCE_FIELD: number_property(BALANCE_FIELD, value),
            "BalanceCategory": object_property("BalanceCategory", category),
        },
    )


def _friendship_edits(
    history: bytes, versions: Mapping[ObjectId, ObjectVersion], stats: HeroStats
) -> list[Edit]:
    friendship = stats.friendship
    if friendship is NO_FRIENDSHIP:
        return []

    return field_edits(
        history,
        versions[friendship.object_id],
        {
            FRIENDSHIP_LEVEL_FIELD: number_property(
                FRIENDSHIP_LEVEL_FIELD, friendship.level
            ),
            FRIENDSHIP_POINTS_FIELD: number_property(
                FRIENDSHIP_POINTS_FIELD, friendship.points
            ),
        },
    )


def with_stats(history: bytes, wanted: Sequence[WantedStats]) -> bytes:
    changed = [stats for stats in wanted if stats.change_count]
    if not changed:
        return history

    versions = newest_versions(
        history, (HERO_CLASS, PLAYER_CLASS, BALANCE_CLASS, FRIENDSHIP_CLASS)
    )
    edits: list[Edit] = []
    for stats in changed:
        hero = versions[stats.current.object_id]
        edits += field_edits(history, hero, _hero_fields(history, hero, stats))
        if stats.is_balance_changed:
            edits += _balance_edits(history, versions, stats.current)

        if stats.is_friendship_changed:
            edits += _friendship_edits(history, versions, stats.current)

    return applied(history, edits)
