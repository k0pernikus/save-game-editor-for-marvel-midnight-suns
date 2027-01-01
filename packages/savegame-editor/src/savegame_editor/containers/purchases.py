from collections.abc import Collection

from savegame_editor.containers.history_edits import applied
from savegame_editor.containers.object_fields import field_edits, newest_versions
from savegame_editor.containers.object_versions import latest_fields
from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.inventory.object_table import InventoryError
from savegame_editor.unreal_format.byte_reader import Reader
from savegame_editor.unreal_format.property_bytes import objects_property

PURCHASES_CLASS = "/Script/CodaGame.GameState_CustomizationPurchaseManager"
PURCHASES_FIELD = "CustomizationItemPurchases"


def paid_pieces(history: bytes) -> tuple[AssetPath, ...]:
    for fields in latest_fields(history, PURCHASES_CLASS).values():
        if PURCHASES_FIELD in fields.values:
            reader = Reader(fields.values[PURCHASES_FIELD], 0)

            return tuple(AssetPath(reader.object_path()) for _ in range(reader.int32()))

    return ()


def with_paid_pieces(history: bytes, added: Collection[AssetPath]) -> bytes:
    paid = paid_pieces(history)
    new = [piece for piece in added if piece not in paid]
    if not new:
        return history

    versions = newest_versions(history, (PURCHASES_CLASS,))
    if not versions:
        raise InventoryError("the list of bought clothes is missing in this save")

    manager = next(iter(versions.values()))
    field = objects_property(
        PURCHASES_FIELD,
        [
            *paid,
            *new,
        ],
    )

    return applied(
        history,
        field_edits(
            history,
            manager,
            {
                PURCHASES_FIELD: field,
            },
        ),
    )
