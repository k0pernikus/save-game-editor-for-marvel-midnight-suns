from collections.abc import Mapping

from savegame_window.editing.form import Form, changes


def assert_changes(form: Form, expected_changes: Mapping[str, int]) -> None:
    actual_changes = changes(form).amounts
    assert actual_changes == expected_changes, (
        f"expected the changes {expected_changes}, got {actual_changes}"
    )


def assert_contents_are_shuffled(form: Form) -> None:
    actual = changes(form).contents
    assert actual == "shuffled", "expected the shuffle to be written, got none"


def assert_enabled_reagents(form: Form, expected_names: list[str]) -> None:
    actual_names = [
        row.resource.name for row in form.rows_of("Reagents") if row.enabled
    ]
    assert actual_names == expected_names, (
        f"expected {expected_names} to be editable, got {actual_names}"
    )
