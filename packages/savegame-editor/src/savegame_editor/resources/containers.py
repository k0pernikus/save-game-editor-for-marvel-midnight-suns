from dataclasses import dataclass

from savegame_editor.inventory.asset_path import asset_in
from savegame_editor.resources.resource import (
    Resource,
    ResourceName,
    Section,
    SectionTitle,
)

ITEMS = "/Game/Coda/Templates/Items"
MOST_AT_ONCE = 50


@dataclass(frozen=True, slots=True)
class Rarity:
    label: str
    prefix: str


@dataclass(frozen=True, slots=True)
class Kind:
    section: SectionTitle
    name: str
    folder: str
    asset: str


RARITIES = (
    Rarity(label="Common", prefix=""),
    Rarity(label="Rare", prefix="rare-"),
    Rarity(label="Epic", prefix="epic-"),
    Rarity(label="Legendary", prefix="legendary-"),
)
KINDS = (
    Kind(
        section="Gamma Coils to add",
        name="gamma-coil",
        folder="EnemyLoot/Equipment",
        asset="EnemyLoot_Equipment_Hydra",
    ),
    Kind(
        section="Intel Caches to add",
        name="intel-cache",
        folder="Artifacts/Procedural",
        asset="Artifact_Tactics",
    ),
    Kind(
        section="Artifacts to add",
        name="artifact",
        folder="Artifacts/Procedural",
        asset="Artifact_Mystic",
    ),
)
CONTAINER_SECTIONS = tuple(
    Section(
        title=kind.section,
        resources=tuple(
            Resource(
                name=ResourceName(f"{rarity.prefix}{kind.name}"),
                asset=asset_in(
                    f"{ITEMS}/{kind.folder}", asset=f"{kind.asset}_Rarity{number}"
                ),
                label=rarity.label,
                plenty=0,
                highest=MOST_AT_ONCE,
            )
            for number, rarity in enumerate(RARITIES)
        ),
    )
    for kind in KINDS
)
