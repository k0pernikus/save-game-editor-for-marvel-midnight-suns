from collections.abc import Collection, Iterable, Iterator, Mapping
from dataclasses import dataclass

from savegame_editor.containers.kits import ObjectId
from savegame_editor.containers.object_ids import ids_in
from savegame_editor.inventory.object_table import (
    NO_PREVIOUS_VERSION,
    GameObject,
    read_objects,
)
from savegame_editor.unreal_format.property_tags import Property, properties


@dataclass(frozen=True, slots=True)
class ObjectVersion:
    object_id: ObjectId
    item: GameObject
    fields: tuple[Property, ...]


@dataclass(frozen=True, slots=True)
class LatestFields:
    values: Mapping[str, bytes]


def _identity(
    history: bytes,
    item: GameObject,
    fields: Iterable[Property],
    known: Mapping[int, ObjectId],
) -> ObjectId:
    if item.previous_version != NO_PREVIOUS_VERSION:
        return known[item.previous_version]

    found = next(field for field in fields if field.name == "ObjectID")

    return ids_in(history[found.value_offset : found.end])[0].number


def object_versions(
    history: bytes, class_names: Collection[str]
) -> Iterator[ObjectVersion]:
    known: dict[int, ObjectId] = {}
    for index, item in enumerate(read_objects(history)):
        if item.class_name not in class_names:
            continue

        fields = tuple(properties(history, item.data_offset, numbered=True))
        known[index] = _identity(history, item, fields, known)
        yield ObjectVersion(object_id=known[index], item=item, fields=fields)


def latest_fields(history: bytes, class_name: str) -> Mapping[ObjectId, LatestFields]:
    latest: dict[ObjectId, LatestFields] = {}
    for version in object_versions(history, (class_name,)):
        changed = {
            field.name: history[field.value_offset : field.end]
            for field in version.fields
        }
        earlier = latest.get(version.object_id, LatestFields(values={}))
        latest[version.object_id] = LatestFields(
            values={
                **earlier.values,
                **changed,
            }
        )

    return latest
