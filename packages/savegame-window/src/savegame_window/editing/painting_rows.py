from collections import Counter
from dataclasses import dataclass

from savegame_editor.paintings.gallery import (
    EMPTY,
    Frame,
    Picture,
    WantedGallery,
    in_stock,
    owned_from_the_start,
    owned_paintings,
)
from savegame_editor.resources.paintings import Painting, read_paintings
from savegame_editor.room_upgrades.research_catalogue import Project, read_research
from savegame_editor.room_upgrades.upgrade_catalogue import Upgrade, UpgradeRoom
from savegame_editor.room_upgrades.wanted_upgrades import (
    OWN_ROOM,
    WantedUpgrades,
    is_available,
    is_finished,
    is_ticked,
    upgrades_of,
)


@dataclass(frozen=True, slots=True)
class TickRow:
    key: str
    group: str
    label: str
    detail: str
    is_ticked: bool
    is_locked: bool


@dataclass(frozen=True, slots=True)
class PictureChoice:
    picture: Picture
    label: str


def _rooms_of(gallery: WantedGallery, painting: Painting) -> list[str]:
    rooms = Counter(frame.room for frame in gallery.frames if frame.picture == painting)

    return [
        f"{room} ({count} times)" if count > 1 else room
        for room, count in rooms.items()
    ]


def _whereabouts(gallery: WantedGallery, painting: Painting) -> str:
    parts = [
        f"{painting.artist}, {painting.year}",
    ]
    stock = in_stock(gallery)[painting.name]
    rooms = _rooms_of(gallery, painting)
    if stock > 0:
        parts.append(f"{stock} in your inventory")

    if rooms:
        parts.append(f"hangs in: {', '.join(rooms)}")

    return "; ".join(parts)


def painting_rows(gallery: WantedGallery) -> tuple[TickRow, ...]:
    kept = owned_from_the_start(gallery)

    return tuple(
        TickRow(
            key=painting.name,
            group=painting.rarity,
            label=painting.title,
            detail=_whereabouts(gallery, painting),
            is_ticked=painting.name in kept | gallery.added,
            is_locked=painting.name in kept,
        )
        for painting in read_paintings()
    )


def _about_the_upgrade(wanted: WantedUpgrades, upgrade: Upgrade) -> str:
    if is_available(wanted, upgrade) or is_ticked(wanted, upgrade):
        return upgrade.effect

    needed = [
        research.title
        for research in read_research()
        if research.unlock == upgrade.unlock
    ]
    if not needed:
        return f"{upgrade.effect} (not unlocked yet)"

    return f"{upgrade.effect} (needs the research {needed[0]})"


def upgrade_rows(wanted: WantedUpgrades, room: UpgradeRoom) -> tuple[TickRow, ...]:
    return tuple(
        TickRow(
            key=upgrade.path,
            group=upgrade.group,
            label=upgrade.title,
            detail=_about_the_upgrade(wanted, upgrade),
            is_ticked=is_ticked(wanted, upgrade),
            is_locked=room == OWN_ROOM and upgrade.path in wanted.built,
        )
        for upgrade in upgrades_of(wanted, room)
    )


def _about_the_project(project: Project) -> str:
    if project.state == "running":
        return "In progress"

    if not project.research.gives:
        return "Part of a quest"

    return f"Unlocks {project.research.gives}"


def research_rows(wanted: WantedUpgrades) -> tuple[TickRow, ...]:
    return tuple(
        TickRow(
            key=project.research.name,
            group="Research",
            label=project.research.title,
            detail=_about_the_project(project),
            is_ticked=is_finished(wanted, project),
            is_locked=not project.can_be_finished,
        )
        for project in wanted.projects
    )


def picture_title(picture: Picture) -> str:
    if picture is EMPTY:
        return "Empty"

    return picture.title


def shape_of(painting: Painting) -> str:
    return "upright" if painting.is_upright else "wide"


def _is_misfit(picture: Picture, frame: Frame) -> bool:
    return picture is not EMPTY and picture.is_upright != frame.is_upright


def picture_choices(gallery: WantedGallery, frame: Frame) -> tuple[PictureChoice, ...]:
    stock = in_stock(gallery)
    choices = [
        PictureChoice(picture=EMPTY, label=picture_title(EMPTY)),
    ]
    for painting in owned_paintings(gallery):
        label = painting.title
        rooms = _rooms_of(gallery, painting)
        hangs_elsewhere = painting != frame.picture and stock[painting.name] == 0
        if hangs_elsewhere and rooms:
            label = f"{label} (now in: {rooms[0]})"

        if painting.is_upright != frame.is_upright:
            label = f"{label} (black bars, {shape_of(painting)})"

        choices.append(PictureChoice(picture=painting, label=label))

    return tuple(sorted(choices, key=lambda choice: _is_misfit(choice.picture, frame)))
