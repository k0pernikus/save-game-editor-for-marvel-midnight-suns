from collections.abc import Sequence

from savegame_editor.battle.hero_combos import HeroCombo
from savegame_editor.containers.history_edits import Edit, applied
from savegame_editor.containers.kits import ObjectId
from savegame_editor.containers.object_fields import (
    field_edits,
    newest_versions,
    removal_edits,
)
from savegame_editor.containers.object_ids import id_property, ids_in
from savegame_editor.containers.object_versions import latest_fields, object_versions
from savegame_editor.unreal_format.property_bytes import struct_property

ABILITY_CLASS = "/Script/CodaGame.GameState_CodaAbility"
EXTRAS_FIELD = "TacticalMods"


def id_field(name: str, number: ObjectId) -> bytes:
    return struct_property(name, "StateObjectID", id_property(number))


def _without_foreign_extras(history: bytes, combos: Sequence[HeroCombo]) -> bytes:
    abilities = latest_fields(history, ABILITY_CLASS)
    foreign = {
        combo.card
        for combo in combos
        for source in ids_in(abilities[combo.card].values.get(EXTRAS_FIELD, b""))
        if source.number not in combo.heroes
    }
    versions = [
        version
        for version in object_versions(history, (ABILITY_CLASS,))
        if version.object_id in foreign
    ]

    return applied(history, removal_edits(history, versions, EXTRAS_FIELD))


def with_combos(history: bytes, combos: Sequence[HeroCombo]) -> bytes:
    if not combos:
        return history

    cleaned = _without_foreign_extras(history, combos)
    versions = newest_versions(cleaned, (ABILITY_CLASS,))
    edits: list[Edit] = []
    for combo in combos:
        edits += field_edits(
            cleaned,
            versions[combo.card],
            {
                "OwnerID": id_field("OwnerID", combo.first),
                "CasterID": id_field("CasterID", combo.second),
            },
        )

    return applied(cleaned, edits)
