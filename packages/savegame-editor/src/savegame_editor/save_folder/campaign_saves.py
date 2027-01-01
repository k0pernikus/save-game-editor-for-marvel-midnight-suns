from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from savegame_editor.save_file.save_layout import (
    MAGIC_SIZE,
    PREAMBLE_SIZE,
    SaveFormatError,
    split_save,
)
from savegame_editor.save_file.save_title import read_header_text
from savegame_editor.unreal_format.byte_reader import (
    Reader,
    UnrealFormatError,
)

CAMPAIGN_MAGIC = b"ADOC"


@dataclass(frozen=True, slots=True)
class CampaignSave:
    path: Path
    title: str
    written_at: datetime


@dataclass(frozen=True, slots=True)
class UnreadableSave:
    path: Path
    written_at: datetime
    reason: str


type ListedSave = CampaignSave | UnreadableSave


def is_readable(save: ListedSave) -> bool:
    match save:
        case CampaignSave():
            return True
        case UnreadableSave():
            return False


def is_campaign_save(beginning: bytes) -> bool:
    return beginning[:MAGIC_SIZE] == CAMPAIGN_MAGIC


def describe_save(path: Path, beginning: bytes, written_at: datetime) -> ListedSave:
    try:
        header = split_save(beginning).header
        title = read_header_text(header, "SaveFriendlyName")
    except (SaveFormatError, UnrealFormatError) as error:
        return UnreadableSave(path=path, written_at=written_at, reason=str(error))

    return CampaignSave(
        path=path,
        title=title.strip(),
        written_at=written_at,
    )


def _read_beginning(path: Path) -> bytes:
    with path.open("rb") as stream:
        preamble = stream.read(PREAMBLE_SIZE)
        if not is_campaign_save(preamble) or len(preamble) < PREAMBLE_SIZE:
            return preamble

        return preamble + stream.read(Reader(preamble, MAGIC_SIZE).int32())


def list_campaign_saves(files: list[Path]) -> list[ListedSave]:
    listed: list[ListedSave] = []
    for file in files:
        beginning = _read_beginning(file)
        facts = file.stat()
        written_at = datetime.fromtimestamp(facts.st_mtime, UTC)
        if is_campaign_save(beginning):
            listed.append(describe_save(file, beginning, written_at))

    return sorted(listed, key=lambda save: save.written_at, reverse=True)
