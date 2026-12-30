from pathlib import Path

from savegame_editor.save_file.checksum import Checksum
from savegame_editor.save_file.save_codec import SaveFile
from savegame_editor.save_file.save_title import read_header_text
from savegame_editor.unreal_format.byte_reader import (
    int32_bytes,
    string_bytes,
)

SNAPSHOTS = Path(__file__).parent / "snapshots"


def _tag(name: str, kind: str, size: int) -> bytes:
    return string_bytes(name) + string_bytes(kind) + int32_bytes(size) + int32_bytes(0)


def save_titled(title: str, save_id: bytes) -> SaveFile:
    text = string_bytes(title)
    header = b"".join(
        [
            bytes(34),
            string_bytes("engine"),
            _tag("SaveFriendlyName", "StrProperty", len(text)),
            b"\x00",
            text,
            _tag("Timestamp", "StructProperty", 8),
            string_bytes("DateTime"),
            bytes(17),
            bytes(8),
            string_bytes("None"),
        ]
    )
    archive = b"".join(
        [
            _tag("SaveID", "StructProperty", len(save_id)),
            string_bytes("Guid"),
            bytes(17),
            save_id,
            _tag("SerializedHistory", "ArrayProperty", 4),
            string_bytes("ByteProperty"),
            b"\x00",
            int32_bytes(0),
            string_bytes("None"),
        ]
    )

    return SaveFile(
        preamble=b"ADOC" + bytes(12) + b"EMIT" + bytes(12),
        header=header,
        archive=archive,
        history=b"the history of a campaign",
    )


def assert_checksums(
    actual_checksums: list[Checksum], expected_checksums: list[Checksum]
) -> None:
    assert actual_checksums == expected_checksums, (
        f"expected the checksums {expected_checksums}, got {actual_checksums}"
    )


def assert_save(actual_save: SaveFile, expected_save: SaveFile) -> None:
    assert actual_save == expected_save, (
        f"expected the save {expected_save}, got {actual_save}"
    )


def assert_unpacked(actual_bytes: bytes, expected_bytes: bytes) -> None:
    assert actual_bytes == expected_bytes, (
        f"expected {len(expected_bytes)} unpacked bytes, got {len(actual_bytes)} others"
    )


def assert_property_names(actual_names: list[str], expected_names: list[str]) -> None:
    assert actual_names == expected_names, (
        f"expected the properties {expected_names}, got {actual_names}"
    )


def assert_written_at(
    actual_save: SaveFile, expected_utc: bytes, expected_local: bytes
) -> None:
    actual_utc = actual_save.preamble[-len(expected_utc) :]
    assert (actual_utc == expected_utc) and (expected_local in actual_save.header), (
        f"expected {expected_utc.hex()} in the preamble and {expected_local.hex()} "
        f"in the header, got {actual_utc.hex()} and {actual_save.header.hex()}"
    )


def assert_renamed(actual_save: SaveFile, title: str, save_id: bytes) -> None:
    actual_title = read_header_text(actual_save.header, "SaveFriendlyName")
    assert (actual_title == title) and (save_id in actual_save.archive), (
        f"expected the name {title!r} and the ID {save_id!r}, got {actual_title!r}"
    )
