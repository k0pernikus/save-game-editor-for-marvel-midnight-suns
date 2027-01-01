import pytest

from savegame_editor.resources.resource import ResourceName
from savegame_window.editing.form import (
    Form,
    opened_form,
    with_shuffled_contents,
    with_value,
)
from savegame_window.editing.undo_history import (
    A_STEP_OF_ITS_OWN,
    UndoHistory,
    can_redo,
    can_undo,
    redone,
    undone,
    with_step,
)

CREDITS = ResourceName("credits")
INTEL = ResourceName("intel")


def _opened() -> Form:
    return opened_form(
        {
            CREDITS: 11,
            INTEL: 25,
        },
        {},
        [],
        [],
    )


def _typed(form: Form, name: ResourceName, history: UndoHistory) -> UndoHistory:
    return with_step(history, form, name)


@pytest.mark.unit
def test_undo_takes_back_one_number_however_many_digits_were_typed() -> None:
    opened = _opened()
    first = with_value(opened, CREDITS, 5)
    second = with_value(first, CREDITS, 50)
    other = with_value(second, INTEL, 9)
    history = _typed(opened, CREDITS, UndoHistory())
    history = _typed(first, CREDITS, history)
    history = _typed(second, INTEL, history)

    once = undone(history, other)
    twice = undone(once.history, once.form)

    assert once.form == second
    assert twice.form == opened
    assert not can_undo(twice.history, twice.form)


@pytest.mark.unit
def test_undo_skips_a_number_that_was_typed_back() -> None:
    opened = _opened()
    shuffled = with_shuffled_contents(opened)
    typed = with_value(shuffled, CREDITS, 5)
    typed_back = with_value(typed, CREDITS, 11)
    history = with_step(UndoHistory(), opened, A_STEP_OF_ITS_OWN)
    history = _typed(shuffled, CREDITS, history)
    history = _typed(typed, CREDITS, history)

    assert undone(history, typed_back).form == opened


@pytest.mark.unit
def test_two_steps_of_their_own_are_undone_one_by_one() -> None:
    opened = _opened()
    richer = with_value(opened, CREDITS, 5)
    shuffled = with_shuffled_contents(richer)
    history = with_step(UndoHistory(), opened, A_STEP_OF_ITS_OWN)
    history = with_step(history, richer, A_STEP_OF_ITS_OWN)

    assert undone(history, shuffled).form == richer


@pytest.mark.unit
def test_redo_brings_back_what_undo_took() -> None:
    opened = _opened()
    richer = with_value(opened, CREDITS, 5)
    history = with_step(UndoHistory(), opened, CREDITS)

    back = undone(history, richer)
    again = redone(back.history, back.form)

    assert again.form == richer
    assert undone(again.history, again.form).form == opened


@pytest.mark.unit
def test_a_new_change_ends_what_can_be_redone() -> None:
    opened = _opened()
    richer = with_value(opened, CREDITS, 5)
    back = undone(with_step(UndoHistory(), opened, CREDITS), richer)

    assert can_redo(back.history)
    assert not can_redo(with_step(back.history, opened, INTEL))
