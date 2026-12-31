import pytest
from item_history import asset_of, item_history, labels

from savegame_editor.combat_items.item_edits import (
    item_like_the_example,
    with_item_totals,
)
from savegame_editor.combat_items.owned_items import ItemAmounts, item_amounts
from savegame_editor.resources.combat_items import ITEMS, CombatItem
from savegame_editor.unreal_format.byte_reader import path_bytes
from savegame_editor.unreal_format.property_tags import properties

HISTORY = item_history(
    [
        "Healing Salve",
        "Focusing Lens",
        "Focusing Lens",
        "Blessed Blade",
    ],
    carried="Blessed Blade",
    seen=[
        "Zinger Protocol",
    ],
)


def assert_amounts(
    actual: ItemAmounts, stored: dict[str, int], carried: dict[str, int]
) -> None:
    amounts = {
        "stored": labels(actual.stored),
        "carried": labels(actual.carried),
    }
    assert amounts == {
        "stored": stored,
        "carried": carried,
    }


@pytest.mark.integration
def test_a_carried_item_is_counted_apart_from_the_stored_ones() -> None:
    assert_amounts(
        item_amounts(HISTORY),
        stored={
            "Healing Salve": 1,
            "Focusing Lens": 2,
            "Blessed Blade": 1,
        },
        carried={
            "Blessed Blade": 1,
        },
    )


@pytest.mark.integration
def test_an_item_that_was_only_seen_is_not_found() -> None:
    assert item_amounts(HISTORY).found == {
        asset_of("Healing Salve"),
        asset_of("Focusing Lens"),
        asset_of("Blessed Blade"),
    }


@pytest.mark.integration
def test_new_totals_add_and_remove_only_the_named_items() -> None:
    edited = with_item_totals(
        HISTORY,
        {
            asset_of("Focusing Lens"): 1,
            asset_of("Blessed Blade"): 0,
            asset_of("Zinger Protocol"): 3,
        },
    )

    assert_amounts(
        item_amounts(edited),
        stored={
            "Healing Salve": 1,
            "Focusing Lens": 1,
            "Zinger Protocol": 3,
        },
        carried={
            "Blessed Blade": 1,
        },
    )


@pytest.mark.integration
def test_a_new_kind_stays_found_after_it_is_used_up() -> None:
    zinger = asset_of("Zinger Protocol")
    added = with_item_totals(
        HISTORY,
        {
            zinger: 1,
        },
    )
    used_up = with_item_totals(
        added,
        {
            zinger: 0,
        },
    )

    assert zinger in item_amounts(used_up).found


@pytest.mark.integration
@pytest.mark.parametrize("item", ITEMS, ids=lambda item: item.resource.name)
def test_every_item_grants_only_its_own_ability(item: CombatItem) -> None:
    data = item_like_the_example(item).data
    fields = {
        found.name: data[found.value_offset : found.end]
        for found in properties(data, 0, numbered=True)
    }
    granted = [
        other.resource.label
        for other in ITEMS
        if path_bytes(other.resource.asset) in fields["GrantedAbilities"]
    ]

    assert granted == [
        item.resource.label,
    ]
