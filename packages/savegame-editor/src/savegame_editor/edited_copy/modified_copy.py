import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from savegame_editor.edited_copy.edited_save import edited_save, write_new_save
from savegame_editor.resources.resource import ResourceName
from savegame_editor.save_file.save_codec import SaveFile
from savegame_editor.save_file.save_title import SaveIdentity, read_header_text
from savegame_editor.save_folder.modified_names import modified_copy_name


@dataclass(frozen=True, slots=True)
class WrittenCopy:
    path: Path
    title: str


def write_modified_copy(
    save: SaveFile, source: Path, wanted: Mapping[ResourceName, int]
) -> WrittenCopy:
    folder = source.parent
    title = read_header_text(save.header, "SaveFriendlyName")
    existing = [file.name for file in folder.iterdir()]
    name = modified_copy_name(title.strip(), existing)
    save_id = uuid.uuid4()
    now = datetime.now(UTC)
    identity = SaveIdentity(
        title=name.title, save_id=save_id.bytes, written_at=now.astimezone()
    )
    target = folder / name.file_name
    write_new_save(edited_save(save, wanted, identity), target)

    return WrittenCopy(path=target, title=name.title)
