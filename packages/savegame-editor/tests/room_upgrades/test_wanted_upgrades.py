from dataclasses import replace

import pytest

from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.room_upgrades.research_catalogue import Project, read_research
from savegame_editor.room_upgrades.upgrade_catalogue import read_upgrades
from savegame_editor.room_upgrades.wanted_upgrades import (
    WantedUpgrades,
    with_available_upgrades_of,
    with_research,
    with_upgrade,
    without_research,
    without_upgrade,
)

UPGRADES = read_upgrades().upgrades
PROJECTS = tuple(Project(research=entry, state="open") for entry in read_research())
ARMORY = next(project for project in PROJECTS if project.research.gives == "Armory")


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
def test_an_upgrade_of_the_own_room_cannot_be_taken_back() -> None:
    title = next(
        upgrade.title for upgrade in UPGRADES if upgrade.room == "Hunter's Quarters"
    )
    wanted = _wanted(title)

    assert without_upgrade(wanted, _path(title)) == wanted


@pytest.mark.unit
def test_removing_a_built_upgrade_also_removes_what_builds_on_it() -> None:
    wanted = _wanted("Foundry", "Foundry II", "Armory")

    removed = without_upgrade(wanted, _path("Foundry"))

    assert {upgrade.title for upgrade in removed.removed_upgrades} == {
        "Foundry",
        "Foundry II",
    }
    assert with_upgrade(removed, _path("Foundry II")) == wanted


@pytest.mark.unit
def test_an_upgrade_finishes_its_research() -> None:
    wanted = replace(_wanted(), projects=PROJECTS)

    built = with_upgrade(wanted, _path("Armory"))

    assert built.finished_research == (ARMORY.research,)
    assert without_research(built, ARMORY.research) == wanted


@pytest.mark.unit
def test_finished_research_makes_its_upgrade_available() -> None:
    wanted = with_research(replace(_wanted(), projects=PROJECTS), ARMORY.research)

    assert_added(
        with_available_upgrades_of(wanted, "Forge"),
        {
            "Armory",
        },
    )


@pytest.mark.unit
def test_quest_research_cannot_be_finished() -> None:
    quest = next(project for project in PROJECTS if not project.research.unlock)
    wanted = replace(_wanted(), projects=PROJECTS)

    assert with_research(wanted, quest.research).change_count == 0


@pytest.mark.unit
def test_only_researched_upgrades_of_the_room_are_built_in_bulk() -> None:
    wanted = replace(
        _wanted("Item Bench"),
        researched=frozenset(
            _path(title) for title in ("Armory", "Item Bench III", "Crucible")
        ),
    )

    assert_added(
        with_available_upgrades_of(wanted, "Forge"),
        {
            "Armory",
        },
    )


@pytest.mark.unit
def test_the_own_room_needs_no_research() -> None:
    wanted = with_available_upgrades_of(_wanted(), "Hunter's Quarters")

    assert {upgrade.room for upgrade in wanted.added_upgrades} == {
        "Hunter's Quarters",
    }
    assert len(wanted.added_upgrades) == len(
        [upgrade for upgrade in UPGRADES if upgrade.room == "Hunter's Quarters"]
    )
