from savegame_editor.inventory.object_table import (
    NO_PREVIOUS_VERSION,
    GameObject,
    InventoryError,
    read_objects,
)
from savegame_editor.unreal_format.property_tags import find_property

INVENTORY_CLASS = "/Script/CodaGame.GameState_CodaInventory"


def _object_id(history: bytes, item: GameObject) -> bytes:
    found = find_property(history, "ObjectID", item.data_offset, numbered=True)

    return history[found.value_offset : found.end]


def inventory_versions(history: bytes) -> list[GameObject]:
    inventories = {
        index: item
        for index, item in enumerate(read_objects(history))
        if item.class_name == INVENTORY_CLASS
    }
    identities = {
        _object_id(history, item)
        for item in inventories.values()
        if item.previous_version == NO_PREVIOUS_VERSION
    }
    if len(identities) != 1:
        raise InventoryError(f"expected one inventory, found {len(identities)}")

    versions: list[GameObject] = []
    index = max(inventories)
    while index != NO_PREVIOUS_VERSION:
        if index not in inventories:
            raise InventoryError(f"inventory version {index} is missing")

        versions.append(inventories[index])
        index = inventories[index].previous_version

    return versions
