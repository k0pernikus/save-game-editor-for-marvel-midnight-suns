from savegame_editor.resources.combat_items import COMBAT_ITEM_SECTIONS
from savegame_editor.resources.containers import CONTAINER_SECTIONS
from savegame_editor.resources.currencies import CURRENCY_SECTIONS
from savegame_editor.resources.gifts import GIFT_SECTIONS
from savegame_editor.resources.paintings import PAINTING_SECTIONS
from savegame_editor.resources.reagents import REAGENT_SECTIONS
from savegame_editor.resources.resource import Category

REAGENTS = Category(title="Reagents", sections=REAGENT_SECTIONS, must_be_found=True)
GIFTS = Category(title="Gifts", sections=GIFT_SECTIONS, must_be_found=False)
COMBAT_ITEMS = Category(
    title="Combat items", sections=COMBAT_ITEM_SECTIONS, must_be_found=True
)
CONTAINERS = Category(
    title="Containers", sections=CONTAINER_SECTIONS, must_be_found=False
)
PAINTINGS = Category(title="Paintings", sections=PAINTING_SECTIONS, must_be_found=False)
AMOUNTS = (
    Category(title="Resources", sections=CURRENCY_SECTIONS, must_be_found=True),
    REAGENTS,
    GIFTS,
)
CATEGORIES = (
    *AMOUNTS,
    COMBAT_ITEMS,
    CONTAINERS,
)
RESOURCES = tuple(
    resource for category in (*AMOUNTS, PAINTINGS) for resource in category.resources
)
FINDABLE = (
    *RESOURCES,
    *COMBAT_ITEMS.resources,
)
