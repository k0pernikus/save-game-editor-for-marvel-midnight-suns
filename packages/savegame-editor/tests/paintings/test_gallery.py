from random import Random

import pytest
from gallery_assertions import (
    assert_no_black_bars,
    assert_nothing_is_lost,
    assert_repeats_evenly,
    owned_copies,
    titles,
)

from savegame_editor.containers.kits import ObjectId
from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.paintings.gallery import (
    EMPTY,
    Frame,
    Picture,
    WantedGallery,
    hung,
    opened_gallery,
    with_built_upgrades,
    with_empty_frames_filled,
    with_every_painting,
    with_frames_shuffled,
    with_painting,
    without_painting,
)
from savegame_editor.resources.paintings import Painting, read_paintings

ROOMS = ("Library", "Barracks")
WALL_FRAMES = AssetPath("/Game/WallFrames.WallFrames")


def _painting(title: str) -> Painting:
    return next(known for known in read_paintings() if known.title == title)


FERRYMAN = _painting("The Ferryman")
WEEDERS = _painting("The Weeders")
SLEEP = _painting("Sleep")
MERCY = _painting("Mercy's Dream")


def _gallery(*pictures: Picture, stored: dict[str, int]) -> WantedGallery:
    return opened_gallery(
        {_painting(title).name: count for title, count in stored.items()},
        tuple(
            Frame(
                object_id=ObjectId(number),
                room="Library",
                label=f"Frame {number}",
                aspect=0.622 if number % 2 == 0 else 1.392,
                picture=picture,
            )
            for number, picture in enumerate(pictures)
        ),
    )


@pytest.mark.unit
def test_hanging_a_painting_takes_it_out_of_the_inventory() -> None:
    before = _gallery(
        EMPTY,
        WEEDERS,
        stored={
            "The Ferryman": 1,
        },
    )

    after = hung(before, ObjectId(1), FERRYMAN)

    assert titles(after) == [
        "empty",
        "The Ferryman",
    ]
    assert_nothing_is_lost(before, after)


@pytest.mark.unit
def test_a_painting_without_a_spare_copy_moves() -> None:
    before = _gallery(FERRYMAN, EMPTY, stored={})

    after = hung(before, ObjectId(1), FERRYMAN)

    assert titles(after) == [
        "empty",
        "The Ferryman",
    ]
    assert_nothing_is_lost(before, after)


@pytest.mark.unit
def test_empty_frames_are_filled_without_touching_the_others() -> None:
    before = _gallery(
        FERRYMAN,
        EMPTY,
        EMPTY,
        stored={
            "The Weeders": 1,
            "Mercy's Dream": 1,
        },
    )

    after = with_empty_frames_filled(before, ROOMS, Random(1))

    assert titles(after) == [
        "The Ferryman",
        "The Weeders",
        "Mercy's Dream",
    ]
    assert_nothing_is_lost(before, after)


@pytest.mark.unit
@pytest.mark.parametrize("seed", range(20))
def test_paintings_repeat_only_when_all_are_used(seed: int) -> None:
    before = _gallery(
        *[
            EMPTY,
        ]
        * 5,
        stored={
            "Sleep": 1,
            "The Ferryman": 1,
        },
    )

    assert_repeats_evenly(with_frames_shuffled(before, ROOMS, Random(seed)))


@pytest.mark.unit
@pytest.mark.parametrize("seed", range(20))
def test_a_shuffle_leaves_out_what_hangs_elsewhere(seed: int) -> None:
    before = _gallery(
        MERCY,
        EMPTY,
        stored={
            "The Weeders": 1,
            "The Ferryman": 1,
        },
    )
    elsewhere = Frame(
        object_id=ObjectId(9),
        room="War Room",
        label="Frame 1",
        aspect=0.622,
        picture=FERRYMAN,
    )
    gallery = opened_gallery(
        {
            WEEDERS.name: 1,
        },
        (*before.frames, elsewhere),
    )

    shuffled = with_frames_shuffled(gallery, ROOMS, Random(seed))

    assert sorted(titles(shuffled)) == [
        "Mercy's Dream",
        "The Ferryman",
        "The Weeders",
    ]


@pytest.mark.unit
@pytest.mark.parametrize("seed", range(20))
def test_a_frame_never_gets_a_painting_of_the_other_shape(seed: int) -> None:
    before = _gallery(
        *[
            EMPTY,
        ]
        * 9,
        stored={
            "Sleep": 1,
            "The Ferryman": 1,
            "Mercy's Dream": 1,
            "Lachrymae": 1,
        },
    )

    shuffled = with_frames_shuffled(before, ROOMS, Random(seed))

    assert_no_black_bars(shuffled)
    assert "empty" not in titles(shuffled)


@pytest.mark.unit
def test_a_frame_stays_empty_when_no_owned_painting_fits() -> None:
    before = _gallery(
        EMPTY,
        EMPTY,
        stored={
            "Sleep": 1,
        },
    )

    filled = with_empty_frames_filled(before, ROOMS, Random(1))

    assert titles(filled) == [
        "empty",
        "Sleep",
    ]


@pytest.mark.unit
def test_nothing_is_hung_when_no_painting_is_owned() -> None:
    before = _gallery(EMPTY, EMPTY, stored={})

    assert with_empty_frames_filled(before, ROOMS, Random(1)) == before


@pytest.mark.unit
def test_an_unticked_painting_leaves_its_frame() -> None:
    before = _gallery(EMPTY, stored={})
    hanging = hung(with_painting(before, SLEEP.name), ObjectId(0), SLEEP)

    after = without_painting(hanging, SLEEP.name)

    assert titles(after) == [
        "empty",
    ]
    assert owned_copies(after) == {}


@pytest.mark.unit
def test_ticking_all_keeps_the_copies_already_owned() -> None:
    before = _gallery(
        FERRYMAN,
        stored={
            "The Ferryman": 2,
        },
    )

    copies = owned_copies(with_every_painting(before))

    assert len(copies) == len(read_paintings())
    assert copies[FERRYMAN.name] == owned_copies(before)[FERRYMAN.name]


@pytest.mark.unit
def test_a_frame_of_an_upgrade_is_used_only_while_it_is_built() -> None:
    to_come = Frame(
        object_id=ObjectId(1),
        room="Hunter's Quarters",
        label="Frame 1",
        aspect=0.622,
        picture=EMPTY,
        comes_with=WALL_FRAMES,
    )
    closed = opened_gallery(
        {
            FERRYMAN.name: 1,
        },
        (to_come,),
    )
    built = with_built_upgrades(closed, frozenset((WALL_FRAMES,)))
    filled = with_empty_frames_filled(built, ("Hunter's Quarters",), Random(1))

    taken_back = with_built_upgrades(filled, frozenset())

    assert titles(closed) == []
    assert titles(filled) == [
        "The Ferryman",
    ]
    assert taken_back.changed_frames == ()
