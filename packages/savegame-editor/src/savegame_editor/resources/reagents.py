from savegame_editor.inventory.asset_path import asset_in
from savegame_editor.resources.resource import (
    COLLECTIBLES,
    Resource,
    ResourceName,
    Section,
)

PLENTY_OF_REAGENTS = 99


def _reagent(name: str, *, asset: str, label: str) -> Resource:
    return Resource(
        name=ResourceName(name),
        asset=asset_in(f"{COLLECTIBLES}/Reagents", asset=f"Reagent_{asset}"),
        label=label,
        plenty=PLENTY_OF_REAGENTS,
    )


REAGENT_SECTIONS = (
    Section(
        title="Mushrooms",
        resources=(
            _reagent(
                "black-trumpet", asset="Mushroom_BlackTrumpet", label="Black trumpet"
            ),
            _reagent(
                "chicken-mushroom", asset="Mushroom_Chicken", label="Chicken mushroom"
            ),
            _reagent("death-cap", asset="Mushroom_DeathCap", label="Death cap"),
            _reagent(
                "dryads-saddle", asset="Mushroom_DryadsSaddle", label="Dryad's saddle"
            ),
            _reagent(
                "oyster-mushroom", asset="Mushroom_Oyster", label="Oyster mushroom"
            ),
        ),
    ),
    Section(
        title="Plants",
        resources=(
            _reagent(
                "corpse-flower", asset="Plant_CorpseFlower", label="Corpse flower"
            ),
            _reagent("doll-eyes", asset="Plant_DollEyes", label="Doll's eyes"),
            _reagent("everbloom", asset="Plant_Everbloom", label="Everbloom"),
            _reagent("moonflower", asset="Plant_MoonFlower", label="Moonflower"),
            _reagent("nightshade", asset="Plant_NightShade", label="Nightshade"),
            _reagent("spider-lily", asset="Plant_SpiderLily", label="Spider lily"),
            _reagent("witch-hazel", asset="Plant_WitchHazel", label="Witch hazel"),
            _reagent("wolfsbane", asset="Plant_Wolfsbane", label="Wolfsbane"),
        ),
    ),
)
