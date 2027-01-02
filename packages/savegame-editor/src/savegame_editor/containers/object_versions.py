from collections import defaultdict
from collections.abc import Collection, Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from functools import cached_property, lru_cache
from heapq import merge

from savegame_editor.containers.kits import ObjectId
from savegame_editor.containers.object_ids import ids_in
from savegame_editor.inventory.object_table import (
    NO_PREVIOUS_VERSION,
    REMEMBERED_TABLES,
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


@dataclass(frozen=True, slots=True)
class GatheredFields:
    values: dict[str, bytes] = field(default_factory=dict)


def _identity(
    history: bytes,
    item: GameObject,
    fields: Iterable[Property],
    known: Mapping[int, ObjectId],
) -> ObjectId:
    if item.previous_version != NO_PREVIOUS_VERSION:
        return known[item.previous_version]

    found = next(found for found in fields if found.name == "ObjectID")

    return ids_in(history[found.value_offset : found.end])[0].number


def _versions(history: bytes, places: Iterable[int]) -> tuple[ObjectVersion, ...]:
    objects = read_objects(history)
    known: dict[int, ObjectId] = {}
    versions: list[ObjectVersion] = []
    for index in places:
        item = objects[index]
        fields = tuple(properties(history, item.data_offset, numbered=True))
        known[index] = _identity(history, item, fields, known)
        versions.append(ObjectVersion(object_id=known[index], item=item, fields=fields))

    return tuple(versions)


class KnownClass:
    def __init__(self, history: bytes) -> None:
        self.history = history
        self.places: list[int] = []

    @cached_property
    def versions(self) -> tuple[ObjectVersion, ...]:
        return _versions(self.history, self.places)

    @cached_property
    def latest(self) -> Mapping[ObjectId, LatestFields]:
        gathered: dict[ObjectId, GatheredFields] = defaultdict(GatheredFields)
        for version in self.versions:
            values = gathered[version.object_id].values
            for found in version.fields:
                values[found.name] = self.history[found.value_offset : found.end]

        return {
            number: LatestFields(values=fields.values)
            for number, fields in gathered.items()
        }


@lru_cache(maxsize=REMEMBERED_TABLES)
def _known_classes(history: bytes) -> Mapping[str, KnownClass]:
    known: dict[str, KnownClass] = {}
    for index, item in enumerate(read_objects(history)):
        if item.class_name not in known:
            known[item.class_name] = KnownClass(history)

        known[item.class_name].places.append(index)

    return known


def _known_class(history: bytes, class_name: str) -> KnownClass:
    return _known_classes(history).get(class_name, KnownClass(history))


def object_versions(
    history: bytes, class_names: Collection[str]
) -> Iterator[ObjectVersion]:
    return merge(
        *[_known_class(history, name).versions for name in class_names],
        key=lambda version: version.item.data_offset,
    )


def latest_fields(history: bytes, class_name: str) -> Mapping[ObjectId, LatestFields]:
    return _known_class(history, class_name).latest
