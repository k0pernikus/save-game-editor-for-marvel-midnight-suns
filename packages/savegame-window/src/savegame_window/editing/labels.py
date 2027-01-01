FOUND_SAVES = "Foun&d saves"
CHOOSE_FOLDER = "Choose fol&der..."
PLENTY = "Give &me plenty of each"
PREVIEW = "Pre&view"
UNDO = "&Undo"
UNDO_ALL = "U&ndo all"
SAVE = "&Save as new save"
SHUFFLE = "Shuff&le contents"
UPGRADE_DECK = "Upgrade a&ll"
UPGRADE_EVERY_DECK = "Upgrade every dec&k"
STATS = "S&tats"
UNLOCK = "Unloc&k"
HEROES = "Heroes"
CLOTHES = "Clothes"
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
    "Cl&othes",
    "&Paintings",
    "Hunter's &Quarters",
    "&Forge",
    "&War Room",
    "&Yard",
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
)
ON_THE_CLOTHES_TAB = (UNLOCK,)


def without_letter(label: str) -> str:
    return label.replace("&", "")


def letter(label: str) -> str:
    marked = label.index("&") + 1

    return label[marked].upper()


_TITLES = {without_letter(title): title for title in TAB_TITLES}


def tab_title(name: str) -> str:
    return _TITLES[name]
