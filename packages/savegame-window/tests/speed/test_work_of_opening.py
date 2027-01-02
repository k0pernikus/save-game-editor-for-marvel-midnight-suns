from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest
from counted_work import calls_in
from save_assertions import save_titled
from small_history import small_history

from savegame_editor.inventory.object_table import read_objects
from savegame_editor.save_file.save_codec import encode_save
from savegame_editor.save_folder.campaign_saves import CampaignSave
from savegame_editor.unreal_format.property_tags import Property, properties
from savegame_window.editing.open_save import open_save

DECK = (
    "Slash",
    "Slash",
    "Quick Slash",
    "Heal",
    "Heal",
    "Dark Heal",
    "Whip",
    "Whip",
)
FEW = 20
MANY = 60
MOST_READINGS = 2.5


def _history(spares: int) -> bytes:
    return small_history(
        DECK,
        [
            "Slash",
        ]
        * spares,
        {},
    )


def _read_once(history: bytes) -> Iterator[Property]:
    for item in read_objects(history):
        yield from properties(history, item.data_offset, numbered=True)


def _written(folder: Path, history: bytes) -> CampaignSave:
    save = replace(save_titled("Day 1", b"A" * 16), history=history)
    path = folder / f"ManualSave_{len(history)}__Day1.sav"
    path.write_bytes(encode_save(save))

    return CampaignSave(
        path=path, title="Day 1", written_at=datetime(2026, 1, 1, tzinfo=UTC)
    )


def assert_read_at_most(actual_readings: float, most_readings: float) -> None:
    assert actual_readings <= most_readings, (
        f"opening a save costs {actual_readings:.1f} times what it takes to read "
        f"every further card once, at most {most_readings} times is fine"
    )


@pytest.mark.integration
def test_opening_a_save_does_not_read_the_same_objects_again(tmp_path: Path) -> None:
    few, many = _history(FEW), _history(MANY)
    small, large = _written(tmp_path, few), _written(tmp_path, many)
    open_save(_written(tmp_path, _history(1)))

    once = calls_in(lambda: list(_read_once(many))) - calls_in(
        lambda: list(_read_once(few))
    )
    opened = calls_in(lambda: open_save(large)) - calls_in(lambda: open_save(small))

    assert_read_at_most(opened / once, MOST_READINGS)
