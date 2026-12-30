from pathlib import Path

import vdf

from savegame_editor.foundation.editor_error import EditorError

GAME_ID = "368260"
FLATPAK_STEAM = Path(".var", "app", "com.valvesoftware.Steam")
STEAM_FOLDERS = (
    Path(".local", "share", "Steam"),
    Path(".steam", "steam"),
    FLATPAK_STEAM / ".local" / "share" / "Steam",
    FLATPAK_STEAM / "data" / "Steam",
    Path("snap", "steam", "common", ".local", "share", "Steam"),
)
PROTON_USER = Path("pfx", "drive_c", "users", "steamuser")
DOCUMENT_FOLDERS = (
    "Documents",
    "My Documents",
)


class SteamLibraryError(EditorError):
    pass


def _library_path(entry: object) -> Path:
    match entry:
        case {"path": str(path)}:
            return Path(path)
        case _:
            raise SteamLibraryError(f"Steam lists a library without a path: {entry}")


def _parsed(listing: Path) -> dict[str, object]:
    try:
        return vdf.loads(listing.read_text(encoding="utf-8"))
    except SyntaxError as error:
        raise SteamLibraryError(f"{listing} is damaged: {error.msg}") from error


def _listed_libraries(steam: Path) -> list[Path]:
    listing = steam / "steamapps" / "libraryfolders.vdf"
    if not listing.is_file():
        return []

    match _parsed(listing):
        case {"libraryfolders": dict(entries)}:
            return [_library_path(entry) for entry in entries.values()]
        case _:
            raise SteamLibraryError(f"{listing} lists no libraries")


def proton_documents(home: Path) -> list[Path]:
    steams = [home / folder for folder in STEAM_FOLDERS]
    libraries = [
        library
        for steam in steams
        for library in [
            steam,
            *_listed_libraries(steam),
        ]
    ]

    return [
        library / "steamapps" / "compatdata" / GAME_ID / PROTON_USER / documents
        for library in libraries
        for documents in DOCUMENT_FOLDERS
    ]
