FOUND_SAVES = "&Found saves"
CHOOSE_FOLDER = "Choose &folder..."
PLENTY = "Give &me plenty of each"
PREVIEW = "&Preview"
UNDO = "&Undo"
UNDO_ALL = "U&ndo all"
SAVE = "&Save as new save"
SHUFFLE = "Shuffle c&ontents"
UPGRADE_DECK = "Upgrade a&ll"
UPGRADE_EVERY_DECK = "Upgra&de all cards"
STATS = "S&tats"
HEROES = "Heroes"
CONTAINERS = "Containers"
TAB_TITLES = (
    "&Resources",
    "Re&agents",
    "&Gifts",
    "Combat &items",
    "&Containers",
    "&Heroes",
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
ON_THE_HEROES_TAB = (
    enable_label("cards"),
    UPGRADE_DECK,
    UPGRADE_EVERY_DECK,
    STATS,
)


def without_letter(label: str) -> str:
    return label.replace("&", "")


def letter(label: str) -> str:
    marked = label.index("&") + 1

    return label[marked].upper()


_TITLES = {without_letter(title): title for title in (*TAB_TITLES, *HERO_TITLES)}


def tab_title(name: str) -> str:
    return _TITLES[name]
