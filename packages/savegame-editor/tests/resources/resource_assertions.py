from collections.abc import Mapping

from savegame_editor.resources.resource import ResourceName


def assert_wanted(
    actual_wanted: Mapping[ResourceName, int],
    expected_wanted: Mapping[ResourceName, int],
) -> None:
    assert actual_wanted == expected_wanted, (
        f"expected the amounts {expected_wanted}, got {actual_wanted}"
    )


def assert_found(
    actual_found: frozenset[ResourceName], expected_found: frozenset[ResourceName]
) -> None:
    assert actual_found == expected_found, (
        f"expected {set(expected_found)} to count as found, got {set(actual_found)}"
    )
