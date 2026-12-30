from collections import Counter
from collections.abc import Collection, Sequence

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


def assert_different_within_a_cache(actual_dealt: Sequence[Operation]) -> None:
    names = [operation.name for operation in actual_dealt]
    twice = [
        first
        for first, second in zip(names[::2], names[1::2], strict=True)
        if first == second
    ]
    assert not twice, f"caches that hold a mission twice: {twice}"


def assert_repeats_are_even(actual_dealt: Sequence[Operation]) -> None:
    amounts = Counter(operation.name for operation in actual_dealt if operation.repeats)
    assert len(amounts) > 1, f"only one mission repeats: {amounts}"
    assert max(amounts.values()) - min(amounts.values()) <= 1, f"dealt {amounts}"
