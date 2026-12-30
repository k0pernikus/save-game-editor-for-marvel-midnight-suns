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
                "black-trumpet", asset="Mushroom_BlackTrumpet", label="Black Trumpet"
            ),
            _reagent(
                "chicken-mushroom", asset="Mushroom_Chicken", label="Chicken Mushroom"
            ),
            _reagent("death-cap", asset="Mushroom_DeathCap", label="Death Cap"),
            _reagent(
                "dryads-saddle", asset="Mushroom_DryadsSaddle", label="Dryad's Saddle"
            ),
            _reagent(
                "oyster-mushroom", asset="Mushroom_Oyster", label="Oyster Mushroom"
            ),
        ),
    ),
    Section(
        title="Plants",
        resources=(
            _reagent(
                "corpse-flower", asset="Plant_CorpseFlower", label="Corpse Flower"
            ),
            _reagent("doll-eyes", asset="Plant_DollEyes", label="Doll's Eyes"),
            _reagent("everbloom", asset="Plant_Everbloom", label="Wundagore Everbloom"),
            _reagent("moonflower", asset="Plant_MoonFlower", label="Moon Flower"),
            _reagent("nightshade", asset="Plant_NightShade", label="Deadly Nightshade"),
            _reagent("spider-lily", asset="Plant_SpiderLily", label="Spider Lily"),
            _reagent("witch-hazel", asset="Plant_WitchHazel", label="Witch Hazel"),
            _reagent("wolfsbane", asset="Plant_Wolfsbane", label="Wolfsbane"),
        ),
    ),
)
