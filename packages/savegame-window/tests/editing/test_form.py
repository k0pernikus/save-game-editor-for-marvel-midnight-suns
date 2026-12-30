import pytest
from form_assertions import (
    assert_changes,
    assert_enabled_reagents,
)

from savegame_editor.resources.catalogue import GIFTS, REAGENTS
from savegame_editor.resources.resource import ResourceName
from savegame_window.editing.form import (
    opened_form,
    with_plenty,
    with_unfound_enabled,
    with_value,
)

CREDITS = ResourceName("credits")
INTEL = ResourceName("intel")
WOLFSBANE = ResourceName("wolfsbane")


@pytest.mark.unit
def test_only_an_edited_amount_is_written() -> None:
    form = opened_form(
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
        opened_form(
            {
                WOLFSBANE: 0,
            }
        ),
        "Reagents",
    )

    assert_enabled_reagents(form, [reagent.name for reagent in REAGENTS.resources])


@pytest.mark.unit
def test_plenty_neither_lowers_an_amount_nor_fills_an_unfound_one() -> None:
    form = opened_form(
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
