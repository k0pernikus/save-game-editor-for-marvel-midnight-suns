from collections.abc import Mapping

import pytest
from form_assertions import (
    assert_changes,
    assert_contents_are_shuffled,
    assert_enabled_reagents,
)

from savegame_editor.resources.catalogue import GIFTS, REAGENTS
from savegame_editor.resources.resource import ResourceName
from savegame_window.editing.form import (
    Form,
    opened_form,
    with_plenty,
    with_shuffled_contents,
    with_unfound_enabled,
    with_value,
)

CREDITS = ResourceName("credits")
INTEL = ResourceName("intel")
WOLFSBANE = ResourceName("wolfsbane")
ARTIFACT = ResourceName("artifact")


def _opened(recorded: Mapping[ResourceName, int]) -> Form:
    return opened_form(recorded, {}, [], [])


@pytest.mark.unit
def test_only_an_edited_amount_is_written() -> None:
    form = _opened(
        {
            CREDITS: 11,
            INTEL: 25,
        }
    )

    assert_changes(
        with_value(form, INTEL, 500),
        {
            INTEL: 500,
        },
    )


@pytest.mark.unit
def test_enabling_unfound_reagents_makes_all_of_them_editable() -> None:
    form = with_unfound_enabled(
        _opened(
            {
                WOLFSBANE: 0,
            }
        ),
        "Reagents",
    )

    assert_enabled_reagents(form, [reagent.name for reagent in REAGENTS.resources])


@pytest.mark.unit
def test_plenty_neither_lowers_an_amount_nor_fills_an_unfound_one() -> None:
    form = _opened(
        {
            CREDITS: 90_000,
            WOLFSBANE: 6,
        }
        | {gift.name: gift.plenty for gift in GIFTS.resources}
    )

    assert_changes(
        with_plenty(form),
        {
            WOLFSBANE: 99,
        },
    )


@pytest.mark.unit
def test_a_shuffle_is_not_lost_by_a_later_edit() -> None:
    form = _opened(
        {
            ARTIFACT: 2,
        }
    )

    assert_contents_are_shuffled(with_value(with_shuffled_contents(form), ARTIFACT, 3))


@pytest.mark.unit
def test_plenty_gives_no_combat_item_the_save_does_not_know() -> None:
    known = ResourceName("healing-salve")
    form = _opened(
        {
            known: 0,
        }
        | {gift.name: gift.plenty for gift in GIFTS.resources}
    )

    assert_changes(
        with_plenty(form),
        {
            known: 5,
        },
    )
