from pathlib import Path

from savegame_editor.save_folder.document_folders import document_folders
from savegame_editor.save_folder.save_names import (
    SAVE_SUFFIX,
    SaveNameError,
    matching_save,
)

GAME_FOLDER = Path("My Games", "Marvel's Midnight Suns")


def saves_in(folder: Path) -> list[Path]:
    if not folder.is_dir():
        return []

    return [file for file in folder.iterdir() if file.suffix == SAVE_SUFFIX]


def default_game_folder(documents: list[Path]) -> Path:
    candidates = [folder / GAME_FOLDER for folder in documents]
    found = [folder for folder in candidates if folder.is_dir()]

    return next(iter(found), candidates[0])


def saves_below(folder: Path) -> list[Path]:
    if not folder.is_dir():
        raise SaveNameError(f"no game folder at {folder}")

    profiles = [entry / "SaveGames" for entry in folder.iterdir() if entry.is_dir()]

    return [
        save
        for place in [
            folder,
            *profiles,
        ]
        for save in saves_in(place)
    ]


def find_save(text: str) -> Path:
    path = Path(text)
    if path.is_file():
        return path

    return matching_save(
        saves_below(default_game_folder(document_folders(Path.home()))), text
    )
