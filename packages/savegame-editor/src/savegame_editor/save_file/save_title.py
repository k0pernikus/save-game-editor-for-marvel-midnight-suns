from dataclasses import replace

from savegame_editor.save_file.save_codec import SaveFile
from savegame_editor.save_file.save_layout import SaveFormatError
from savegame_editor.unreal_format.byte_reader import (
    Reader,
    string_bytes,
)
from savegame_editor.unreal_format.property_tags import (
    Property,
    find_property,
    with_value,
)

ENGINE_VERSION_OFFSET = 34


def _header_property(header: bytes, name: str) -> Property:
    reader = Reader(header, ENGINE_VERSION_OFFSET)
    reader.string()

    return find_property(header, name, reader.offset, numbered=False)


def read_header_text(header: bytes, name: str) -> str:
    found = _header_property(header, name)

    return Reader(header, found.value_offset).string()


def renamed(save: SaveFile, title: str, save_id: bytes) -> SaveFile:
    identity = find_property(save.archive, "SaveID", 0, numbered=False)
    if identity.size != len(save_id):
        raise SaveFormatError("the save ID has an unexpected size")

    return replace(
        save,
        header=with_value(
            save.header,
            _header_property(save.header, "SaveFriendlyName"),
            string_bytes(title),
        ),
        archive=with_value(save.archive, identity, save_id),
    )
