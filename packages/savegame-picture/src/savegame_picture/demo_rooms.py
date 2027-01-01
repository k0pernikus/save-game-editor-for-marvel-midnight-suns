from savegame_editor.containers.kits import ObjectId
from savegame_editor.paintings.gallery import EMPTY, Frame, Picture, opened_gallery
from savegame_editor.paintings.hung_frames import SHAPES, SMALL, UPRIGHT, WIDE
from savegame_editor.resources.paintings import read_paintings
from savegame_editor.room_upgrades.upgrade_catalogue import read_upgrades
from savegame_editor.room_upgrades.wanted_upgrades import WantedUpgrades

COMMON_ROOM = (WIDE, WIDE, WIDE, UPRIGHT, UPRIGHT, UPRIGHT, WIDE, WIDE)
OWN_ROOM = (WIDE, UPRIGHT, UPRIGHT, SMALL, SMALL)
EMPTY_PLACES = {
    5,
    9,
    12,
}
OWNED_PAINTINGS = 22
TO_BE_BUILT = {
    "Regal Fireplace",
    "Armor Stand 2",
    "Weapons Frame",
    "Item Bench III",
    "Laboratory",
}


def _picture(number: int, aspect: float) -> Picture:
    if number in EMPTY_PLACES:
        return EMPTY

    fitting = [
        painting
        for painting in read_paintings()[:OWNED_PAINTINGS]
        if painting.is_upright == (aspect < 1)
    ]

    return fitting[number % len(fitting)]


def _frames() -> tuple[Frame, ...]:
    common = [
        Frame(
            object_id=ObjectId(number),
            room="Common Room",
            label=f"Frame {number + 1}, {SHAPES[aspect]}",
            aspect=aspect,
            picture=_picture(number, aspect),
        )
        for number, aspect in enumerate(COMMON_ROOM)
    ]
    own = [
        Frame(
            object_id=ObjectId(len(COMMON_ROOM) + number),
            room="Hunter's Quarters",
            label=f"Frame {number + 1}, {SHAPES[aspect]}",
            aspect=aspect,
            picture=_picture(len(COMMON_ROOM) + number, aspect),
        )
        for number, aspect in enumerate(OWN_ROOM)
    ]

    return (*common, *own)


DEMO_GALLERY = opened_gallery(
    {painting.name: 1 for painting in read_paintings()[:OWNED_PAINTINGS:3]}, _frames()
)
_COLORS = {
    color.piece: color for color in read_upgrades().colors if color.title == "Purple"
}
DEMO_UPGRADES = WantedUpgrades(
    available=read_upgrades().upgrades,
    built=frozenset(
        upgrade.path
        for upgrade in read_upgrades().upgrades
        if upgrade.title not in TO_BE_BUILT
    ),
    researched=frozenset(
        upgrade.path
        for upgrade in read_upgrades().upgrades
        if upgrade.title != "Laboratory"
    ),
    recorded_colors=_COLORS,
    colors=_COLORS,
)
