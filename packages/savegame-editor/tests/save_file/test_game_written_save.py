import pytest
from save_assertions import SNAPSHOTS, assert_checksums, assert_property_names

from savegame_editor.save_file.checksum import Checksum, read_checksums
from savegame_editor.save_file.compressed_blocks import decompress
from savegame_editor.save_file.save_layout import split_save
from savegame_editor.unreal_format.property_tags import properties


@pytest.mark.unit
def test_the_checksums_of_a_save_the_game_wrote_are_reproduced() -> None:
    content = (SNAPSHOTS / "UserProfile.sav").read_bytes()

    assert_checksums(
        read_checksums(content),
        [
            Checksum(part="header", stored=0x99A1842B, computed=0x99A1842B),
            Checksum(part="contents", stored=0x9600941F, computed=0x9600941F),
        ],
    )


@pytest.mark.unit
def test_the_contents_of_a_save_the_game_wrote_are_read() -> None:
    content = (SNAPSHOTS / "UserProfile.sav").read_bytes()

    archive = decompress(split_save(content).body)

    assert_property_names(
        [found.name for found in properties(archive, 0, numbered=False)],
        [
            "UserSettings",
            "SerializedUserSettings",
        ],
    )
