from savegame_editor.inventory.asset_path import asset_in
from savegame_editor.resources.resource import (
    COLLECTIBLES,
    Resource,
    ResourceName,
    Section,
)

FOLDER = "/Game/Coda/Templates/Items/Resources/Currencies"


def _currency(
    name: str, *, asset: str, label: str, plenty: int, step: int = 100
) -> Resource:
    return Resource(
        name=ResourceName(name),
        asset=asset_in(FOLDER, asset=f"Currency_{asset}"),
        label=label,
        plenty=plenty,
        step=step,
    )


COMPLIMENTS = Resource(
    name=ResourceName("compliments"),
    asset=asset_in(
        "/Game/Coda/Templates/Strategy/Friendship", asset="Currency_Confidence"
    ),
    label="Compliments",
    plenty=20,
)
ARCANE_KEY = Resource(
    name=ResourceName("arcane-key"),
    asset=asset_in(f"{COLLECTIBLES}/Containers", asset="Collectable_ArcaneKey"),
    label="Arcane",
    plenty=20,
)
CURRENCY_SECTIONS = (
    Section(
        title="Currencies",
        resources=(
            _currency("credits", asset="Credits", label="Credits", plenty=5000),
            _currency("intel", asset="Intel", label="Intel", plenty=500),
            _currency("gloss", asset="Gloss", label="Gloss", plenty=5000),
            COMPLIMENTS,
        ),
    ),
    Section(
        title="Essences",
        resources=(
            _currency(
                "attack-essence", asset="Crafting_Attack", label="Attack", plenty=1000
            ),
            _currency(
                "skill-essence", asset="Crafting_Skill", label="Skill", plenty=1000
            ),
            _currency(
                "heroic-essence", asset="Crafting_Heroic", label="Heroic", plenty=1000
            ),
        ),
    ),
    Section(
        title="Blueprints",
        resources=(
            _currency(
                "blueprint",
                asset="Blueprint_Rarity0",
                label="Common",
                plenty=20,
                step=10,
            ),
            _currency(
                "rare-blueprint",
                asset="Blueprint_Rarity1",
                label="Rare",
                plenty=20,
                step=10,
            ),
            _currency(
                "epic-blueprint",
                asset="Blueprint_Rarity2",
                label="Epic",
                plenty=20,
                step=10,
            ),
            _currency(
                "legendary-blueprint",
                asset="Blueprint_Rarity3",
                label="Legendary",
                plenty=20,
                step=10,
            ),
        ),
    ),
    Section(title="Keys", resources=(ARCANE_KEY,)),
)
