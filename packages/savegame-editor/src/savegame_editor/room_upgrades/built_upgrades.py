from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from savegame_editor.containers.kits import ObjectId
from savegame_editor.containers.object_ids import ids_in
from savegame_editor.containers.object_versions import latest_fields
from savegame_editor.inventory.amounts import current_amounts
from savegame_editor.inventory.asset_path import AssetPath, asset_in
from savegame_editor.room_upgrades.research_projects import known_projects
from savegame_editor.room_upgrades.upgrade_catalogue import (
    ColoredPiece,
    RoomColor,
    read_upgrades,
)
from savegame_editor.room_upgrades.wanted_upgrades import WantedUpgrades
from savegame_editor.unreal_format.byte_reader import ActorPath, Reader

RESEARCH_LEVEL = asset_in(
    "/Game/Coda/Templates/Items/Resources/RoomLevels", asset="Resource_RoomLevel_Forge"
)
PLACE_CLASS = "/Script/CodaGame.GameState_RoomUpgradeObject"
SUPPORTED_FIELD = "SupportedUpgrades"
SHOWN_FIELD = "VisualizedUpgrade"
COLOR_FIELD = "CustomizedPalette"
ACTORS_FIELD = "UpgradeActors"
CREATED_FIELD = "ChildActorStateIDs"
PLACE_OF_A_FRAME = "TemplateActor"
COLORED_UPGRADES: Mapping[str, ColoredPiece] = {
    "RoomUpgrade_HuntersQuarters_Bed": "Bed",
    "RoomUpgrade_HuntersQuarters_Curtains": "Curtains",
}


@dataclass(frozen=True, slots=True)
class UpgradePlace:
    object_id: ObjectId
    supported: tuple[AssetPath, ...]
    color: AssetPath
    actors: tuple[ActorPath, ...]
    created: tuple[ObjectId, ...]


def _paths(value: bytes) -> tuple[AssetPath, ...]:
    reader = Reader(value, 0)

    return tuple(AssetPath(reader.object_path()) for _ in range(reader.int32()))


def _actors(value: bytes) -> tuple[ActorPath, ...]:
    reader = Reader(value, 0)

    return tuple(reader.actor_path() for _ in range(reader.int32()))


def _created(fields: Mapping[str, bytes]) -> tuple[ObjectId, ...]:
    return tuple(found.number for found in ids_in(fields.get(CREATED_FIELD, b"")))


def _color_path(fields: Mapping[str, bytes]) -> AssetPath:
    if COLOR_FIELD not in fields:
        return AssetPath("None")

    return AssetPath(Reader(fields[COLOR_FIELD], 0).object_path())


def upgrade_places(history: bytes) -> Iterable[UpgradePlace]:
    for object_id, fields in latest_fields(history, PLACE_CLASS).items():
        if SUPPORTED_FIELD in fields.values:
            yield UpgradePlace(
                object_id=object_id,
                supported=_paths(fields.values[SUPPORTED_FIELD]),
                color=_color_path(fields.values),
                actors=_actors(fields.values[ACTORS_FIELD]),
                created=_created(fields.values),
            )


def piece_of(place: UpgradePlace) -> Iterable[ColoredPiece]:
    for path in place.supported:
        for name, piece in COLORED_UPGRADES.items():
            if path.endswith(f".{name}"):
                yield piece


def _shown_color(piece: ColoredPiece, path: AssetPath) -> RoomColor:
    colors = [color for color in read_upgrades().colors if color.piece == piece]
    default = next(color for color in colors if color.title == "Default")

    return next((color for color in colors if color.path == path), default)


def owned_upgrades(history: bytes) -> WantedUpgrades:
    places = list(upgrade_places(history))
    supported = {path for place in places for path in place.supported}
    amounts = current_amounts(history)
    available = tuple(
        upgrade for upgrade in read_upgrades().upgrades if upgrade.path in supported
    )
    colors = {
        piece: _shown_color(piece, place.color)
        for place in places
        for piece in piece_of(place)
    }

    level = amounts[RESEARCH_LEVEL].value if RESEARCH_LEVEL in amounts else 0

    return WantedUpgrades(
        available=available,
        built=frozenset(
            upgrade.path
            for upgrade in available
            if upgrade.path in amounts and amounts[upgrade.path].value > 0
        ),
        researched=frozenset(
            upgrade.path
            for upgrade in available
            if upgrade.unlock in amounts and amounts[upgrade.unlock].value > 0
        ),
        projects=known_projects(history),
        recorded_level=level,
        level=level,
        recorded_colors=colors,
        colors=colors,
    )
