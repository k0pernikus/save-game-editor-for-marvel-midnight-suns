import pytest
from inventory_assertions import Version, assert_history, history_of

from savegame_editor.inventory.amounts import (
    current_amounts,
    with_amounts,
)
from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.inventory.object_table import InventoryError

CREDITS = AssetPath("/Game/Credits")
INTEL = AssetPath("/Game/Intel")
EVERBLOOM = AssetPath("/Game/Everbloom")


@pytest.mark.unit
def test_an_uncollected_resource_is_added_to_the_newest_version() -> None:
    history = history_of(
        Version(
            previous=-1,
            amounts={
                CREDITS: 82,
            },
        ),
        Version(
            previous=0,
            amounts={
                INTEL: 25,
            },
        ),
    )

    edited = with_amounts(
        history,
        {
            CREDITS: 9,
            EVERBLOOM: 5,
        },
    )

    assert_history(
        edited,
        Version(
            previous=-1,
            amounts={
                CREDITS: 9,
            },
        ),
        Version(
            previous=0,
            amounts={
                INTEL: 25,
                EVERBLOOM: 5,
            },
        ),
    )


@pytest.mark.unit
def test_a_repeated_snapshot_is_edited_in_its_newest_version_only() -> None:
    history = history_of(
        Version(
            previous=-1,
            amounts={
                CREDITS: 71,
            },
        ),
        Version(
            previous=-1,
            amounts={
                CREDITS: 71,
            },
        ),
        Version(
            previous=1,
            amounts={
                CREDITS: 75,
            },
        ),
    )

    edited = with_amounts(
        history,
        {
            CREDITS: 9,
        },
    )

    assert_history(
        edited,
        Version(
            previous=-1,
            amounts={
                CREDITS: 71,
            },
        ),
        Version(
            previous=-1,
            amounts={
                CREDITS: 71,
            },
        ),
        Version(
            previous=1,
            amounts={
                CREDITS: 9,
            },
        ),
    )


@pytest.mark.unit
def test_inventories_of_two_owners_are_rejected() -> None:
    history = history_of(
        Version(
            previous=-1,
            amounts={
                CREDITS: 1,
            },
            owner=1,
        ),
        Version(
            previous=-1,
            amounts={
                CREDITS: 2,
            },
            owner=2,
        ),
    )

    with pytest.raises(InventoryError, match="found 2"):
        current_amounts(history)
