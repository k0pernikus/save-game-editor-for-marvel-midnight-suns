import pytest
from item_history import item_history

from savegame_editor.combat_items.equipment import (
    owned_equipment,
    with_equipment,
    with_equipped,
)
from savegame_editor.combat_items.owned_items import item_amounts
from savegame_editor.resources.combat_items import ITEMS

HISTORY = item_history(
    in_the_inventory=[
        "Healing Salve",
    ],
    carried="Blessed Blade",
    seen=[],
)
SALVE = next(item for item in ITEMS if item.resource.label == "Healing Salve")


@pytest.mark.integration
def test_another_item_is_equipped_and_the_stored_ones_stay() -> None:
    opened = owned_equipment(HISTORY)

    after = with_equipment(HISTORY, with_equipped(opened, 0, SALVE.resource.asset))

    assert [item.label for item in owned_equipment(after).current] == [
        "Healing Salve",
    ]
    assert item_amounts(after).stored == item_amounts(HISTORY).stored


@pytest.mark.integration
def test_the_same_item_again_changes_nothing() -> None:
    opened = owned_equipment(HISTORY)
    first = opened.current[0].asset
    there = with_equipped(opened, 0, SALVE.resource.asset)

    assert with_equipment(HISTORY, with_equipped(there, 0, first)) == HISTORY
