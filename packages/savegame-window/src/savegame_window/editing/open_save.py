import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from savegame_editor.edited_copy.edited_save import (
    edited_save,
    write_new_save,
)
from savegame_editor.inventory.amounts import current_amounts
from savegame_editor.resources.catalogue import RESOURCES
from savegame_editor.resources.resource import ResourceName
from savegame_editor.save_file.save_codec import SaveFile, decode_save
from savegame_editor.save_folder.campaign_saves import CampaignSave
from savegame_editor.save_folder.modified_names import modified_copy_name


@dataclass(frozen=True, slots=True)
class OpenSave:
    source: CampaignSave
    save: SaveFile
    recorded: Mapping[ResourceName, int]


@dataclass(frozen=True, slots=True)
class WrittenCopy:
    path: Path
    title: str


def open_save(source: CampaignSave) -> OpenSave:
    save = decode_save(source.path.read_bytes())
    amounts = current_amounts(save.history)
    recorded = {
        resource.name: amounts[resource.asset].value
        for resource in RESOURCES
        if resource.asset in amounts
    }

    return OpenSave(source=source, save=save, recorded=recorded)


def write_modified_copy(
    opened: OpenSave, wanted: Mapping[ResourceName, int]
) -> WrittenCopy:
    folder = opened.source.path.parent
    existing = [file.name for file in folder.iterdir()]
    name = modified_copy_name(opened.source.title, existing)
    save_id = uuid.uuid4()
    edited = edited_save(opened.save, wanted, name.title, save_id.bytes)
    target = folder / name.file_name
    write_new_save(edited, target)

    return WrittenCopy(path=target, title=name.title)
