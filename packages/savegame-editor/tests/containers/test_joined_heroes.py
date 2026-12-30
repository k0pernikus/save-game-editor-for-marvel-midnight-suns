from collections.abc import Mapping

import pytest

from savegame_editor.containers.joined_heroes import has_joined
from savegame_editor.unreal_format.byte_reader import int32_bytes

BLOCKED = (
    b"\x01\x00\x00\x00\x24\x00\x00\x00"
    b"Quest.Flag.Character.RequestBlocked\x00\x00\x00\x00\x00"
)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        pytest.param(
            {
                "BehaviorQuestTags": BLOCKED,
                "MissionCount": int32_bytes(2),
            },
            False,
            id="a guest on two missions has not joined",
        ),
        pytest.param(
            {
                "BehaviorQuestTags": BLOCKED,
                "CardPacksOpened": int32_bytes(1),
            },
            True,
            id="everyone is blocked during a mission",
        ),
        pytest.param(
            {
                "BehaviorQuestTags": int32_bytes(0),
            },
            True,
            id="a hero who has just joined",
        ),
    ],
)
def test_who_has_joined(fields: Mapping[str, bytes], expected: bool) -> None:
    assert has_joined(fields) is expected
