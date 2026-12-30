import ctypes
import sys
from pathlib import Path

from savegame_editor.save_folder.proton_folders import proton_documents

PERSONAL_DOCUMENTS = 5
LONGEST_PATH = 260


def document_folders(home: Path) -> list[Path]:
    usual = home / "Documents"
    if sys.platform != "win32":
        return [
            usual,
            *proton_documents(home),
        ]

    path = ctypes.create_unicode_buffer(LONGEST_PATH)
    result = ctypes.windll.shell32.SHGetFolderPathW(
        None, PERSONAL_DOCUMENTS, None, 0, path
    )
    if result < 0:
        raise ctypes.WinError(result)

    return [
        Path(path.value),
        usual,
    ]
