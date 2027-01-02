import pytest
from counted_work import window_calls_in
from window_assertions import (
    assert_nothing_made,
    assert_within,
    handles_below,
    locked_out_of_view,
    places_below,
)

from savegame_picture.demo_battle import demo_battle, demo_equipment
from savegame_picture.demo_window import PROGRESS, changed_form
from savegame_window.editing.form import Form, with_equipment, with_hand
from savegame_window.editing.pages import HEROES, PAGES
from savegame_window.window.edit_pane import Steps
from savegame_window.window.editor_window import EditorWindow
from savegame_window.window.hero_page import HeroPage

OTHER_ID = 500
MOST_MADE_IN_A_STEP = 12
MOST_MOVED = 25
MOST_FOR_A_HERO = 450
MOST_FOR_A_SAVE = 300


def _other_save() -> Form:
    form = with_hand(changed_form(), demo_battle(OTHER_ID))

    return with_equipment(form, demo_equipment(OTHER_ID))


@pytest.mark.window
def test_opening_a_save_makes_controls_only_on_the_page_in_view(
    empty: EditorWindow,
) -> None:
    before = handles_below(empty)
    empty.editing.show_save(_other_save(), PROGRESS)
    in_view = handles_below(empty.editing.book.GetCurrentPage())

    assert_nothing_made(before | in_view, handles_below(empty))


@pytest.mark.window
def test_every_page_is_ready_before_its_first_visit(prepared: EditorWindow) -> None:
    before = handles_below(prepared)
    for number in range(len(PAGES)):
        prepared.editing.show_page(number)

    assert_nothing_made(before, handles_below(prepared))


@pytest.mark.window
def test_another_save_uses_the_controls_that_are_there(prepared: EditorWindow) -> None:
    before = handles_below(prepared)
    prepared.editing.show_save(_other_save(), PROGRESS)
    for number in range(len(PAGES)):
        prepared.editing.show_page(number)

    assert_nothing_made(before, handles_below(prepared))


@pytest.mark.window
def test_another_save_takes_few_window_calls(prepared: EditorWindow) -> None:
    form = _other_save()
    calls = window_calls_in(lambda: prepared.editing.show_save(form, PROGRESS))

    assert_within(
        {
            "opening": sum(calls.values()),
        },
        MOST_FOR_A_SAVE,
        "window calls",
    )


@pytest.mark.window
def test_the_pages_are_prepared_a_few_controls_at_a_time(
    unprepared: EditorWindow,
) -> None:
    made: dict[str, int] = {}
    known = len(handles_below(unprepared))
    for number, _ in enumerate(unprepared.editing.steps):
        now = len(handles_below(unprepared))
        made[f"step {number}"] = now - known
        known = now

    assert_within(made, MOST_MADE_IN_A_STEP, "controls made in a step")


def _heroes_without_balance(window: EditorWindow) -> HeroPage:
    window.editing.show_page(PAGES.index(HEROES))
    page = window.editing.heroes
    page.heroes.move(1)

    return page


@pytest.mark.window
def test_switching_heroes_leaves_the_rows_where_they_are(
    prepared: EditorWindow,
) -> None:
    page = _heroes_without_balance(prepared)
    moved: dict[str, int] = {}
    for title in page.heroes.titles[2:]:
        before = places_below(page.list)
        page.heroes.move(1)
        moved[title] = len(places_below(page.list) - before)

    assert_within(moved, MOST_MOVED, "controls moved by switching heroes")


@pytest.mark.window
def test_switching_heroes_takes_few_window_calls(prepared: EditorWindow) -> None:
    heroes = _heroes_without_balance(prepared).heroes
    calls = {
        title: sum(window_calls_in(lambda: heroes.move(1)).values())
        for title in heroes.titles[2:]
    }

    assert_within(calls, MOST_FOR_A_HERO, "window calls for a hero")


@pytest.mark.window
def test_saving_locks_only_the_page_in_view(prepared: EditorWindow) -> None:
    form = changed_form()
    prepared.editing.show_progress(form, "", is_busy=True, steps=Steps())
    locked = locked_out_of_view(prepared)
    prepared.editing.show_progress(form, "", is_busy=False, steps=Steps())

    assert locked == []
