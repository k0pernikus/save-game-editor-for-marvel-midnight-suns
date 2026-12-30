from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta

from savegame_editor.save_file.save_codec import SaveFile
from savegame_editor.save_file.save_layout import SaveFormatError
from savegame_editor.unreal_format.byte_reader import (
    Reader,
    int64_bytes,
    string_bytes,
)
from savegame_editor.unreal_format.property_tags import (
    Property,
    find_property,
    with_value,
)

ENGINE_VERSION_OFFSET = 34
TIME_OFFSET = 24
YEAR_ONE = datetime(1, 1, 1, tzinfo=UTC)
MICROSECOND = timedelta(microseconds=1)
TICKS_PER_MICROSECOND = 10


@dataclass(frozen=True, slots=True)
class SaveIdentity:
    title: str
    save_id: bytes
    written_at: datetime


def _header_property(header: bytes, name: str) -> Property:
    reader = Reader(header, ENGINE_VERSION_OFFSET)
    reader.string()

    return find_property(header, name, reader.offset, numbered=False)


def read_header_text(header: bytes, name: str) -> str:
    found = _header_property(header, name)

    return Reader(header, found.value_offset).string()


def _ticks(clock: datetime) -> bytes:
    since_year_one = clock.replace(tzinfo=UTC) - YEAR_ONE

    return int64_bytes(since_year_one // MICROSECOND * TICKS_PER_MICROSECOND)


def identified(save: SaveFile, identity: SaveIdentity) -> SaveFile:
    saved_id = find_property(save.archive, "SaveID", 0, numbered=False)
    if saved_id.size != len(identity.save_id):
        raise SaveFormatError("the save ID has an unexpected size")

    written_at = identity.written_at
    stamped = with_value(
        save.header, _header_property(save.header, "Timestamp"), _ticks(written_at)
    )

    return replace(
        save,
        preamble=save.preamble[:TIME_OFFSET] + _ticks(written_at.astimezone(UTC)),
        header=with_value(
            stamped,
            _header_property(stamped, "SaveFriendlyName"),
            string_bytes(identity.title),
        ),
        archive=with_value(save.archive, saved_id, identity.save_id),
    )
