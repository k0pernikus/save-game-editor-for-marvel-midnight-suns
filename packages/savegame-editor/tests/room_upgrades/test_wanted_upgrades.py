import pytest

from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.room_upgrades.upgrade_catalogue import read_upgrades
from savegame_editor.room_upgrades.wanted_upgrades import (
    WantedUpgrades,
    with_every_upgrade_of,
    with_upgrade,
    without_upgrade,
)

UPGRADES = read_upgrades().upgrades


def _wanted(*built: str) -> WantedUpgrades:
    return WantedUpgrades(
        available=UPGRADES,
        built=frozenset(upgrade.path for upgrade in UPGRADES if upgrade.title in built),
    )


def _path(title: str) -> AssetPath:
    return next(upgrade.path for upgrade in UPGRADES if upgrade.title == title)


def assert_added(wanted: WantedUpgrades, titles: set[str]) -> None:
    assert {upgrade.title for upgrade in wanted.added_upgrades} == titles


@pytest.mark.unit
def test_an_upgrade_brings_everything_it_builds_on() -> None:
    wanted = with_upgrade(_wanted("Item Bench"), _path("Item Bench III"))

    assert_added(
        wanted,
        {
            "Item Bench II",
            "Item Bench III",
        },
    )


@pytest.mark.unit
def test_an_unticked_upgrade_takes_along_what_builds_on_it() -> None:
    both = with_upgrade(_wanted(), _path("Foundry II"))

    assert_added(without_upgrade(both, _path("Foundry")), set())


@pytest.mark.unit
def test_a_built_upgrade_cannot_be_taken_back() -> None:
    wanted = _wanted("Foundry")

    assert without_upgrade(wanted, _path("Foundry")).built == wanted.built


@pytest.mark.unit
def test_unlocking_a_room_leaves_the_other_rooms_alone() -> None:
    wanted = with_every_upgrade_of(_wanted("Whisper Web"), "War Room")

    assert {upgrade.room for upgrade in wanted.added_upgrades} == {
        "War Room",
    }
