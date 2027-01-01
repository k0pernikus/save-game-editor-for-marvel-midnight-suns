from collections.abc import Collection, Mapping
from dataclasses import dataclass

from savegame_editor.containers.history_edits import Edit, grown_object
from savegame_editor.containers.kits import ObjectId
from savegame_editor.containers.object_versions import ObjectVersion, object_versions


@dataclass(frozen=True, slots=True)
class Span:
    start: int
    end: int


def newest_versions(
    history: bytes, class_names: Collection[str]
) -> Mapping[ObjectId, ObjectVersion]:
    return {
        version.object_id: version for version in object_versions(history, class_names)
    }


def _spans(version: ObjectVersion) -> Mapping[str, Span]:
    spans: dict[str, Span] = {}
    start = version.item.data_offset
    for found in version.fields:
        spans[found.name] = Span(start=start, end=found.end)
        start = found.end

    return spans


def removal_edits(
    history: bytes, versions: Collection[ObjectVersion], name: str
) -> list[Edit]:
    edits: list[Edit] = []
    for version in versions:
        spans = _spans(version)
        if name in spans:
            size = spans[name].end - spans[name].start
            edits += [
                grown_object(history, version.item, -size),
                Edit(offset=spans[name].start, replaced=size, data=b""),
            ]

    return edits


def field_edits(
    history: bytes, version: ObjectVersion, wanted: Mapping[str, bytes]
) -> list[Edit]:
    if not wanted:
        return []

    spans = _spans(version)
    end = version.fields[-1].end
    replaced = [
        Edit(
            offset=spans[name].start,
            replaced=spans[name].end - spans[name].start,
            data=data,
        )
        for name, data in wanted.items()
        if name in spans
    ]
    added = b"".join(data for name, data in wanted.items() if name not in spans)
    edits = [
        *replaced,
        Edit(offset=end, replaced=0, data=added),
    ]
    growth = sum(len(edit.data) - edit.replaced for edit in edits)

    return [
        grown_object(history, version.item, growth),
        *edits,
    ]
