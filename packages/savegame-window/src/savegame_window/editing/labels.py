OPENED_SAVE = "Opene&d save"
BACK_TO_SAVES = "Back to all saves"
OPEN_SAVE = "&Open"
OPEN_FILE = "Open &file..."
CHOOSE_FOLDER = "Choose fol&der..."
DO_ALL = "Do &all ticked"
ALSO_REWARDS = "Also unlock c&hallenge and quest rewards"
PREVIEW = "Pre&view"
UNDO = "&Undo"
REDO = "&Redo"
UNDO_ALL = "U&ndo all"
SAVE = "&Save as new save"
SHUFFLE = "Shuff&le contents"
OFFER_UNFOUND = "Also &offer cards not found yet"
OFFER_COLLARS = "Also offer &collars not earned yet"
UPGRADE_DECK = "Upgrade th&is deck"
UPGRADE_EVERY_DECK = "Upgrade every dec&k"
HEROES_LIST = "&Heroes"
ROOMS_LIST = "Roo&ms"
STATS = "S&tats"
UNLOCK = "Unloc&k"
AMOUNT = "&Amount"
ONLY_MISSING = "Only &missing"
UPGRADED_EFFECTS = "Upgraded e&ffects"
ONLY_LOCKED = "Only &locked"
HEROISM = "&Heroism"
ADD_SPECIAL = "&Add special card"
TAKE = "&To your hand"
DISCARD = "To played / d&iscarded"
EXHAUST = "E&xhaust"
PUT_BACK = "To the draw &pile"
TICK_ALL = "&Tick all paintings"
RESEARCH_LEVEL = "Research &level"
BUILD_ALL = "Build all availa&ble"
FILL_FRAMES = "Fill &empty frames"
SHUFFLE_FRAMES = "Shuff&le all frames"
FILL_EVERY_ROOM = "Fill &empty frames in all rooms"
SHUFFLE_EVERY_ROOM = "Shuff&le frames in all rooms"


def enable_label(what: str) -> str:
    return f"&Enable {what} not found yet"


ALWAYS_SHOWN = (
    OPENED_SAVE,
    PREVIEW,
    UNDO,
    REDO,
    UNDO_ALL,
    SAVE,
)
ON_THE_LIST_OF_SAVES = (
    OPENED_SAVE,
    OPEN_SAVE,
    OPEN_FILE,
)
WITHOUT_SAVES = (
    CHOOSE_FOLDER,
    OPEN_FILE,
)
ON_THE_QUICK_PAGE = (
    DO_ALL,
    ALSO_REWARDS,
)
ON_THE_COMBAT_ITEMS_TAB = (enable_label("combat items"),)
ON_THE_CONTAINERS_TAB = (
    enable_label("containers"),
    SHUFFLE,
)
ON_THE_PAINTINGS_TAB = (
    TICK_ALL,
    FILL_EVERY_ROOM,
    SHUFFLE_EVERY_ROOM,
)
ON_THE_OTHER_ROOMS_PAGE = (
    ROOMS_LIST,
    FILL_FRAMES,
    SHUFFLE_FRAMES,
)
ON_THE_ROOM_TABS = (
    BUILD_ALL,
    FILL_FRAMES,
    SHUFFLE_FRAMES,
)
ON_THE_FORGE_PAGE = (
    BUILD_ALL,
    RESEARCH_LEVEL,
)
ON_THE_HEROES_TAB = (
    OFFER_COLLARS,
    OFFER_UNFOUND,
    UPGRADE_DECK,
    UPGRADE_EVERY_DECK,
    HEROES_LIST,
    STATS,
)
ON_THE_CLOTHES_TAB = (
    UNLOCK,
    ONLY_LOCKED,
)
ON_THE_CARD_PAGE = (
    AMOUNT,
    ONLY_MISSING,
    UPGRADED_EFFECTS,
)
ON_THE_BATTLE_PAGE = (
    HEROISM,
    ADD_SPECIAL,
    TAKE,
    DISCARD,
    EXHAUST,
    PUT_BACK,
)


def letter(label: str) -> str:
    marked = label.index("&") + 1

    return label[marked].upper()
