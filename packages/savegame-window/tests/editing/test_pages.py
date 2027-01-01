from dataclasses import replace

import pytest

from savegame_editor.resources.resource import ResourceName
from savegame_editor.room_upgrades.upgrade_catalogue import read_upgrades
from savegame_editor.room_upgrades.wanted_upgrades import (
    WantedUpgrades,
    with_available_upgrades_of,
)
from savegame_window.editing.form import (
    Form,
    changes,
    opened_form,
    with_shuffled_contents,
    with_value,
)
from savegame_window.editing.pages import PAGES, change_counts


def _changed_form() -> Form:
    opened = opened_form({}, {}, [], [])
    every = read_upgrades().upgrades
    upgrades = WantedUpgrades(
        available=every, researched=frozenset(upgrade.path for upgrade in every)
    )
    form = with_value(opened, ResourceName("credits"), 5)
    shuffled = with_shuffled_contents(with_value(form, ResourceName("artifact"), 2))

    return replace(shuffled, upgrades=with_available_upgrades_of(upgrades, "Forge"))


@pytest.mark.unit
def test_each_change_is_counted_on_the_page_it_was_made_on() -> None:
    counts = change_counts(_changed_form())

    assert {page: count for page, count in counts.items() if count} == {
        "Resources": 1,
        "Containers": 2,
        "Forge": 12,
    }


@pytest.mark.unit
def test_the_pages_account_for_every_change() -> None:
    form = _changed_form()
    counts = change_counts(form)

    assert set(counts) == set(PAGES)
    assert sum(counts.values()) == changes(form).count
