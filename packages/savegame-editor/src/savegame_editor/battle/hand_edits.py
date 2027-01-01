from collections.abc import Sequence

from savegame_editor.battle.battle_hand import NO_BATTLE, BattleCard, BattleHand
from savegame_editor.battle.current_battle import DECK_CLASS, PILE_FIELDS
from savegame_editor.containers.history_edits import applied
from savegame_editor.containers.object_fields import field_edits, newest_versions
from savegame_editor.containers.object_ids import id_property
from savegame_editor.unreal_format.property_bytes import structs_property


def pile_bytes(field: str, cards: Sequence[BattleCard]) -> bytes:
    return structs_property(
        field, "StateObjectID", [id_property(card.object_id) for card in cards]
    )


def with_hand(history: bytes, wanted: BattleHand) -> bytes:
    if wanted is NO_BATTLE or wanted.change_count == 0:
        return history

    version = newest_versions(history, (DECK_CLASS,))[wanted.deck]

    return applied(
        history,
        field_edits(
            history,
            version,
            {
                field: pile_bytes(field, wanted.cards_in(pile))
                for pile, field in PILE_FIELDS.items()
                if pile in wanted.changed_piles
            },
        ),
    )
