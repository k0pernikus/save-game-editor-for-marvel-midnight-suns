from pathlib import Path

import pytest
from name_assertions import assert_game_folder

from savegame_editor.save_folder.game_folder import default_game_folder
from savegame_editor.save_folder.proton_folders import proton_documents


@pytest.mark.integration
def test_proton_saves_in_a_second_steam_library_are_found(tmp_path: Path) -> None:
    home = tmp_path / "home"
    card = tmp_path / "sd-card"
    listing = home / ".local/share/Steam/steamapps/libraryfolders.vdf"
    listing.parent.mkdir(parents=True)
    listing.write_text(
        f'"libraryfolders"\n{{\n\t"0"\n\t{{\n\t\t"path"\t\t"{card.as_posix()}"\n\t}}\n}}\n',
        encoding="utf-8",
    )
    user = card / "steamapps/compatdata/368260/pfx/drive_c/users/steamuser"
    saves = user / "My Documents/My Games/Marvel's Midnight Suns"
    saves.mkdir(parents=True)

    assert_game_folder(default_game_folder(proton_documents(home)), saves)
