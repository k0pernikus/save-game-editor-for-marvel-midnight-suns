from collections.abc import Mapping

from savegame_editor.wardrobe.wanted_wardrobe import Group

FOUND_SAVES = "Foun&d saves"
CHOOSE_FOLDER = "Choose fol&der..."
PLENTY = "Give &me plenty of each"
PREVIEW = "Pre&view"
UNDO = "&Undo"
UNDO_ALL = "U&ndo all"
SAVE = "&Save as new save"
SHUFFLE = "Shuffle c&ontents"
UPGRADE_DECK = "Upgrade a&ll"
UPGRADE_EVERY_DECK = "Upgrade every dec&k"
STATS = "S&tats"
CARDS_AND_STATS = "Cards and stats"
CLOTHES = "Cl&othes"
UNLOCK_CLOTHES: Mapping[Group, str] = {
    "No challenges": "All &but challenges",
    "Everything": "Unloc&k all",
    "Findable": "Findab&le ones",
    "Earned": "&Earned ones",
    "Colors": "&Just colors",
}
HEROES = "Heroes"
CONTAINERS = "Containers"
PAINTINGS = "Paintings"
TICK_ALL = "&Tick all paintings"
BUILD_ALL = "Unloc&k all upgrades"
FILL_FRAMES = "Fill &empty frames"
SHUFFLE_FRAMES = "Shuff&le all frames"
TAB_TITLES = (
    "&Resources",
    "Re&agents",
    "&Gifts",
    "Combat &items",
    "&Containers",
    "&Heroes",
    "&Paintings",
    "Hunter's &Quarters",
    "&Forge",
    "&War Room",
    "&Yard",
)
HERO_TITLES = (
    "The &Hunter",
    "&Blade",
    "Captain &America",
    "&Captain Marvel",
    "&Deadpool",
    "D&octor Strange",
    "&Ghost Rider",
    "Hul&k",
    "&Iron Man",
    "&Magik",
    "Mo&rbius",
    "&Nico Minoru",
    "Scar&let Witch",
    "&Spider-Man",
    "S&torm",
    "&Venom",
    "&Wolverine",
)


def enable_label(what: str) -> str:
    return f"&Enable {what} not found yet"


ALWAYS_SHOWN = (
    FOUND_SAVES,
    PLENTY,
    PREVIEW,
    UNDO,
    UNDO_ALL,
    SAVE,
    *TAB_TITLES,
)
ON_THE_COMBAT_ITEMS_TAB = (enable_label("combat items"),)
ON_THE_CONTAINERS_TAB = (
    enable_label("containers"),
    SHUFFLE,
)
ON_THE_PAINTINGS_TAB = (
    TICK_ALL,
    FILL_FRAMES,
    SHUFFLE_FRAMES,
)
ON_THE_ROOM_TABS = (
    BUILD_ALL,
    FILL_FRAMES,
    SHUFFLE_FRAMES,
)
ON_THE_HEROES_TAB = (
    enable_label("cards"),
    UPGRADE_DECK,
    UPGRADE_EVERY_DECK,
    STATS,
    CLOTHES,
)
AMONG_THE_CLOTHES = (
    *UNLOCK_CLOTHES.values(),
    STATS,
    CLOTHES,
)


def without_letter(label: str) -> str:
    return label.replace("&", "")


def letter(label: str) -> str:
    marked = label.index("&") + 1

    return label[marked].upper()


_TITLES = {without_letter(title): title for title in (*TAB_TITLES, *HERO_TITLES)}


def tab_title(name: str) -> str:
    return _TITLES[name]
