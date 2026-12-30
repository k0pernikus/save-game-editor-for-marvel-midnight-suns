from pathlib import Path

import pytest
from name_assertions import assert_listed_files
from save_assertions import SNAPSHOTS, save_titled

from savegame_editor.save_file.save_codec import encode_save
from savegame_editor.save_folder.campaign_saves import (
    list_campaign_saves,
)


@pytest.mark.integration
def test_settings_files_of_the_game_are_not_listed(tmp_path: Path) -> None:
    campaign = tmp_path / "ManualSave_0__Day1.sav"
    campaign.write_bytes(encode_save(save_titled("Day 1", b"A" * 16)))

    listed = list_campaign_saves(
        [
            SNAPSHOTS / "UserProfile.sav",
            campaign,
        ]
    )

    assert_listed_files(
        listed,
        [
            campaign,
        ],
    )
