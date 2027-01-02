from savegame_editor.containers.kits import ObjectId
from savegame_editor.hunter_gear.gear_catalogue import read_hunter_gear
from savegame_editor.hunter_gear.wanted_gear import WantedGear

OWNED = ("Balanced Collar", "Obsidian Collar", "Unity Collar", "Vengeance")
WORN = ("Obsidian Collar", "Vengeance")


def _demo_gear() -> WantedGear:
    known = {gear.title: gear for gear in read_hunter_gear()}
    worn = {known[title].slot: known[title] for title in WORN}

    return WantedGear(
        owned={
            known[title].path: ObjectId(place) for place, title in enumerate(OWNED, 1)
        },
        recorded=worn,
        current=worn,
    )


DEMO_GEAR = _demo_gear()
