from dataclasses import replace

import pytest

from savegame_editor.containers.kits import ObjectId
from savegame_editor.paintings.gallery import (
    EMPTY,
    Frame,
    RoomTitle,
    opened_gallery,
    with_painting,
)
from savegame_editor.resources.paintings import read_paintings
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

ROOMS: tuple[RoomTitle, ...] = ("War Room", "Library", "Hunter's Quarters")
PAINTING = read_paintings()[0]


def _changed_form() -> Form:
    opened = opened_form({}, {}, [], [])
    every = read_upgrades().upgrades
    upgrades = WantedUpgrades(
        available=every, researched=frozenset(upgrade.path for upgrade in every)
    )
    form = with_value(opened, ResourceName("credits"), 5)
    shuffled = with_shuffled_contents(with_value(form, ResourceName("artifact"), 2))

    frames = tuple(
        Frame(
            object_id=ObjectId(number),
            room=room,
            label="Frame",
            aspect=1,
            picture=EMPTY,
        )
        for number, room in enumerate(ROOMS)
    )
    gallery = with_painting(opened_gallery({}, frames), PAINTING.name)
    hung = tuple(replace(frame, picture=PAINTING) for frame in frames)

    return replace(
        shuffled,
        gallery=replace(gallery, frames=hung),
        upgrades=with_available_upgrades_of(upgrades, "Forge"),
    )


@pytest.mark.unit
def test_each_change_is_counted_on_the_page_it_was_made_on() -> None:
    counts = change_counts(_changed_form())

    assert {page: count for page, count in counts.items() if count} == {
        "Resources": 1,
        "Containers": 2,
        "Forge": 12,
        "Hunter's Quarters": 1,
        "Paintings in other rooms": 2,
        "Painting collection": 1,
    }


@pytest.mark.unit
def test_the_pages_account_for_every_change() -> None:
    form = _changed_form()
    counts = change_counts(form)

    assert set(counts) == set(PAGES)
    assert sum(counts.values()) == changes(form).count
