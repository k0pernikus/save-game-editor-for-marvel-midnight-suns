from pathlib import Path

from savegame_editor.save_folder.proton_folders import proton_documents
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


def default_game_folder(home: Path) -> Path:
    usual = home / "Documents" / GAME_FOLDER
    if usual.is_dir():
        return usual

    candidates = [documents / GAME_FOLDER for documents in proton_documents(home)]
    found = [folder for folder in candidates if folder.is_dir()]

    return next(iter(found), usual)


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

    return matching_save(saves_below(default_game_folder(Path.home())), text)
