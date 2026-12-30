from pathlib import Path

from savegame_editor.save_folder.campaign_saves import ListedSave
from savegame_editor.save_folder.modified_names import CopyName


def assert_copy_name(actual_name: CopyName, expected_name: CopyName) -> None:
    assert actual_name == expected_name, f"expected {expected_name}, got {actual_name}"


def assert_listed_files(
    actual_saves: list[ListedSave], expected_files: list[Path]
) -> None:
    actual_files = [save.path for save in actual_saves]
    assert actual_files == expected_files, (
        f"expected {expected_files} to be listed, got {actual_files}"
    )


def assert_game_folder(actual_folder: Path, expected_folder: Path) -> None:
    assert actual_folder == expected_folder, (
        f"expected the saves in {expected_folder}, got {actual_folder}"
    )
