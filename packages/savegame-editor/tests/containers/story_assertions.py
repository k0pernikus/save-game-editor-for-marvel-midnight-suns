from collections import Counter
from collections.abc import Collection

from savegame_editor.containers.loot import Operation, read_loot
from savegame_editor.containers.stories import StoryProgress, is_offered


def assert_offered(
    progress: StoryProgress, expected: Collection[str], unexpected: Collection[str]
) -> None:
    offered = {
        operation.name
        for operation in read_loot().operations
        if is_offered(operation, progress)
    }
    missing, extra = set(expected) - offered, set(unexpected) & offered
    assert (missing, extra) == (set(), set()), (
        f"not offered: {missing}, offered too early: {extra}"
    )


def assert_no_story_twice(dealt: list[Operation]) -> None:
    counts = Counter(operation.name for operation in dealt if not operation.repeats)
    twice = [name for name, count in counts.items() if count > 1]
    assert not twice, f"one-time stories dealt more than once: {twice}"


def assert_dealt_names(dealt: list[Operation], expected: str) -> None:
    repeating = {operation.name for operation in dealt if operation.repeats}
    assert expected in repeating, f"expected {expected} as filler, got {repeating}"
