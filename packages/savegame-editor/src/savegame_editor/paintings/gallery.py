from collections import Counter
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, field, replace
from random import Random
from typing import Literal

from savegame_editor.containers.kits import ObjectId
from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.resources.paintings import Painting, read_paintings
from savegame_editor.resources.resource import ResourceName

type RoomTitle = Literal[
    "Hunter's Quarters",
    "Common Room",
    "War Room",
    "Library",
    "Caretaker's Room",
    "Barracks",
]
SHARED_ROOMS: tuple[RoomTitle, ...] = (
    "Common Room",
    "War Room",
    "Library",
    "Caretaker's Room",
    "Barracks",
)
EVERY_ROOM: tuple[RoomTitle, ...] = (
    *SHARED_ROOMS,
    "Hunter's Quarters",
)
EMPTY = sentinel("EMPTY")
ALWAYS_THERE = sentinel("ALWAYS_THERE")
type Picture = Painting | EMPTY
type ComesWith = AssetPath | ALWAYS_THERE


@dataclass(frozen=True, slots=True)
class Frame:
    object_id: ObjectId
    room: RoomTitle
    label: str
    aspect: float
    picture: Picture
    comes_with: ComesWith = ALWAYS_THERE

    @property
    def is_upright(self) -> bool:
        return self.aspect < 1


@dataclass(frozen=True, slots=True)
class WantedGallery:
    stored: Mapping[ResourceName, int] = field(default_factory=dict)
    recorded: tuple[Frame, ...] = ()
    frames: tuple[Frame, ...] = ()
    added: frozenset[ResourceName] = frozenset()
    built: frozenset[AssetPath] = frozenset()

    @property
    def usable_frames(self) -> tuple[Frame, ...]:
        return tuple(
            frame
            for frame in self.frames
            if frame.comes_with is ALWAYS_THERE or frame.comes_with in self.built
        )

    @property
    def changed_frames(self) -> tuple[Frame, ...]:
        before = {frame.object_id: frame.picture for frame in self.recorded}

        return tuple(
            frame for frame in self.frames if before[frame.object_id] != frame.picture
        )

    @property
    def change_count(self) -> int:
        return len(self.added) + len(self.changed_frames)


def opened_gallery(
    stored: Mapping[ResourceName, int], frames: tuple[Frame, ...]
) -> WantedGallery:
    return WantedGallery(stored=stored, recorded=frames, frames=frames)


def _hanging(frames: Collection[Frame]) -> Counter[ResourceName]:
    return Counter(frame.picture.name for frame in frames if frame.picture is not EMPTY)


def in_stock(gallery: WantedGallery) -> Mapping[ResourceName, int]:
    owned = Counter(gallery.stored) + _hanging(gallery.recorded)
    owned.update(gallery.added)
    hanging = _hanging(gallery.frames)

    return {
        painting.name: max(0, owned[painting.name] - hanging[painting.name])
        for painting in read_paintings()
    }


def changed_stock(gallery: WantedGallery) -> Mapping[ResourceName, int]:
    return {
        name: amount
        for name, amount in in_stock(gallery).items()
        if amount != gallery.stored.get(name, 0)
    }


def owned_from_the_start(gallery: WantedGallery) -> frozenset[ResourceName]:
    stored = {name for name, amount in gallery.stored.items() if amount > 0}

    return frozenset(stored | _hanging(gallery.recorded).keys())


def owned_paintings(gallery: WantedGallery) -> tuple[Painting, ...]:
    owned = owned_from_the_start(gallery) | gallery.added

    return tuple(painting for painting in read_paintings() if painting.name in owned)


def with_painting(gallery: WantedGallery, name: ResourceName) -> WantedGallery:
    if name in owned_from_the_start(gallery):
        return gallery

    return replace(gallery, added=gallery.added | frozenset((name,)))


def without_painting(gallery: WantedGallery, name: ResourceName) -> WantedGallery:
    if name not in gallery.added:
        return gallery

    emptied = {
        frame.object_id: EMPTY
        for frame in gallery.frames
        if frame.picture is not EMPTY and frame.picture.name == name
    }
    kept = frozenset(other for other in gallery.added if other != name)

    return _with_pictures(replace(gallery, added=kept), emptied)


def with_every_painting(gallery: WantedGallery) -> WantedGallery:
    names = {painting.name for painting in read_paintings()}

    return replace(gallery, added=frozenset(names - owned_from_the_start(gallery)))


def _with_pictures(
    gallery: WantedGallery, pictures: Mapping[ObjectId, Picture]
) -> WantedGallery:
    return replace(
        gallery,
        frames=tuple(
            replace(frame, picture=pictures.get(frame.object_id, frame.picture))
            for frame in gallery.frames
        ),
    )


def with_built_upgrades(
    gallery: WantedGallery, built: frozenset[AssetPath]
) -> WantedGallery:
    changed = replace(gallery, built=built)
    usable = {frame.object_id for frame in changed.usable_frames}

    return _with_pictures(
        changed,
        {
            frame.object_id: EMPTY
            for frame in changed.frames
            if frame.object_id not in usable
        },
    )


def _emptied_for(
    gallery: WantedGallery, target: ObjectId, picture: Picture
) -> Mapping[ObjectId, Picture]:
    if picture is EMPTY or in_stock(gallery)[picture.name] > 0:
        return {}

    others = [
        frame.object_id
        for frame in gallery.frames
        if frame.picture == picture and frame.object_id != target
    ]

    return dict.fromkeys(others[:1], EMPTY)


def hung(gallery: WantedGallery, target: ObjectId, picture: Picture) -> WantedGallery:
    emptied = _emptied_for(gallery, target, picture)

    return _with_pictures(
        gallery,
        {
            **emptied,
            target: picture,
        },
    )


def _dealt(
    frames: list[Frame],
    fresh: list[Painting],
    owned: list[Painting],
    random: Random,
) -> Mapping[ObjectId, Picture]:
    if not owned:
        return {frame.object_id: EMPTY for frame in frames}

    dealt: dict[ObjectId, Picture] = {}
    left = random.sample(fresh, len(fresh))
    for frame in random.sample(frames, len(frames)):
        if not left:
            left = random.sample(owned, len(owned))

        dealt[frame.object_id] = left.pop()

    return dealt


def _of_shape(paintings: Iterable[Painting], *, is_upright: bool) -> list[Painting]:
    return [painting for painting in paintings if painting.is_upright == is_upright]


def _filled(
    gallery: WantedGallery, targets: list[Frame], random: Random
) -> WantedGallery:
    owned = owned_paintings(gallery)
    chosen = {frame.object_id for frame in targets}
    staying = _hanging(
        [frame for frame in gallery.frames if frame.object_id not in chosen]
    )
    fresh = [painting for painting in owned if painting.name not in staying]
    dealt: dict[ObjectId, Picture] = {}
    for is_upright in (True, False):
        dealt |= _dealt(
            [frame for frame in targets if frame.is_upright == is_upright],
            _of_shape(fresh, is_upright=is_upright),
            _of_shape(owned, is_upright=is_upright),
            random,
        )

    return _with_pictures(gallery, dealt)


def fillable_frames(
    gallery: WantedGallery, rooms: Collection[RoomTitle]
) -> tuple[Frame, ...]:
    shapes = {painting.is_upright for painting in owned_paintings(gallery)}

    return tuple(
        frame
        for frame in gallery.usable_frames
        if frame.room in rooms and frame.is_upright in shapes
    )


def with_empty_frames_filled(
    gallery: WantedGallery, rooms: Collection[RoomTitle], random: Random
) -> WantedGallery:
    empty = [
        frame
        for frame in gallery.usable_frames
        if frame.room in rooms and frame.picture is EMPTY
    ]

    return _filled(gallery, empty, random)


def with_frames_shuffled(
    gallery: WantedGallery, rooms: Collection[RoomTitle], random: Random
) -> WantedGallery:
    return _filled(
        gallery,
        [frame for frame in gallery.usable_frames if frame.room in rooms],
        random,
    )
