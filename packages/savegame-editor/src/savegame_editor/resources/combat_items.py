from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

from savegame_editor.foundation.text_cut import cut
from savegame_editor.inventory.asset_path import AssetPath, asset_in
from savegame_editor.resources.resource import (
    Resource,
    ResourceName,
    Section,
    SectionTitle,
)

type Rarity = Literal[0, 1, 2, 3]
type Essence = Literal["Attack", "Skill", "Heroic"]

FOLDER = "/Game/Coda/Templates/Abilities/Items"
DEADPOOL = "/Game/DLC_Deadpool/Templates/Abilities/Items"
MORBIUS = "/DLC_Morbius/Templates/Abilities/Items"
VENOM = "/Game/DLC_Venom/Templates/Abilities/Items"
PLENTY_OF_ITEMS = 5
MOST_ITEMS = 99


@dataclass(frozen=True, slots=True)
class Salvage:
    essence: Essence
    amount: int


@dataclass(frozen=True, slots=True)
class CombatItem:
    resource: Resource
    rarity: Rarity
    salvage: Salvage


USUAL_SALVAGE: Mapping[Rarity, Salvage] = {
    0: Salvage("Skill", 5),
    1: Salvage("Skill", 13),
    2: Salvage("Skill", 18),
    3: Salvage("Skill", 25),
}
RARITY_TITLES: Mapping[Rarity, SectionTitle] = {
    0: "Common",
    1: "Rare",
    2: "Epic",
    3: "Legendary",
}


def _with_salvage(
    label: str, rarity: Rarity, asset: str, salvage: Salvage, folder: str = FOLDER
) -> CombatItem:
    title = cut(label, " (").before
    name = title.lower()

    return CombatItem(
        resource=Resource(
            name=ResourceName(name.replace(" ", "-")),
            asset=asset_in(folder, asset=f"Ability_Item_{asset}"),
            label=label,
            plenty=PLENTY_OF_ITEMS,
            step=1,
            highest=MOST_ITEMS,
        ),
        rarity=rarity,
        salvage=salvage,
    )


def _item(label: str, rarity: Rarity, asset: str, folder: str = FOLDER) -> CombatItem:
    return _with_salvage(label, rarity, asset, USUAL_SALVAGE[rarity], folder)


ITEMS = (
    _with_salvage("Agility Serum", 0, "AgilitySerum", Salvage("Attack", 7)),
    _with_salvage("Battlefield Scanner", 0, "BattlefieldScanner", Salvage("Heroic", 5)),
    _with_salvage("Charm of Clarity", 0, "CharmOfClarity", Salvage("Skill", 2)),
    _with_salvage("Focusing Lens", 0, "FocusingLens", Salvage("Skill", 2)),
    _item("Healing Salve", 0, "HealingSalve"),
    _item("Mercury Totem", 0, "MercuryTotem"),
    _with_salvage("Nanotech Weave", 0, "NanotechWeave", Salvage("Heroic", 10)),
    _with_salvage("Recovery Nanobot", 0, "RecoveryNanobot", Salvage("Skill", 5)),
    _item("Strength Tonic", 0, "StrengthTonic"),
    _with_salvage("Anti-Material Charm", 1, "AntiMaterialCharm", Salvage("Skill", 10)),
    _with_salvage(
        "Armor-Piercing Charm", 1, "ArmorPiercingCharm", Salvage("Attack", 10)
    ),
    _with_salvage("Blessed Blade", 1, "BlessedBlade", Salvage("Heroic", 10)),
    _with_salvage("Focusing Beacon", 1, "FocusingBeacon", Salvage("Skill", 10)),
    _item("Fury Totem", 1, "FuryTotem"),
    _with_salvage(
        "Greater Healing Salve", 1, "GreaterHealingSalve", Salvage("Attack", 13)
    ),
    _item("Greater Strength Tonic", 1, "GreaterStrengthPotion"),
    _item("Ironoak Charm", 1, "IronoakCharm"),
    _with_salvage("Nanite Edge", 1, "NaniteEdge", Salvage("Attack", 10)),
    _item("Rune of Aggression", 1, "RuneOfAggression"),
    _with_salvage("Targeting Module", 1, "TargetingModule", Salvage("Skill", 7)),
    _with_salvage("Vampiric Essence", 1, "VampiricEssence", Salvage("Attack", 10)),
    _with_salvage(
        "Battlefield Scanner Mk II", 2, "BattlefieldScannerMkII", Salvage("Heroic", 12)
    ),
    _item("Dread Mark (Morbius DLC)", 2, "DreadMark", MORBIUS),
    _with_salvage(
        "Greater Charm of Clarity", 2, "GreaterCharmOfClarity", Salvage("Skill", 10)
    ),
    _with_salvage(
        "Major Strength Tonic", 2, "MajorStrengthPotion", Salvage("Attack", 19)
    ),
    _with_salvage("Neural Enhancer", 2, "NeuralEnhancer", Salvage("Heroic", 10)),
    _with_salvage("Obsidian Athame", 2, "ObsidianAthame", Salvage("Attack", 7)),
    _with_salvage(
        "Rune of Invigoration", 2, "RuneOfInvigoration", Salvage("Heroic", 10)
    ),
    _with_salvage("Rune of Vertigo", 2, "RuneOfVertigo", Salvage("Skill", 7)),
    _item("Symbiote Bomb (Venom DLC)", 2, "SymbioteBomb", VENOM),
    _with_salvage("Utility Belt", 2, "UtilityBelt", Salvage("Skill", 5)),
    _item("Vial of Shadows", 2, "VialOfShadows"),
    _item("Blessed Relic", 3, "BlessedRelic"),
    _with_salvage("Channeling Hex", 3, "ChannelingHex", Salvage("Attack", 7)),
    _item("Creed Repellent", 3, "CreedRepellant"),
    _item("Cursed Effigy", 3, "CursedEffigy"),
    _item("Effort Maximizer (Deadpool DLC)", 3, "EffortMaximizer", DEADPOOL),
    _item("Gamma Agitator", 3, "GammaAgitator"),
    _item("Gamma Reversion Pulse", 3, "GammaReversionPulse"),
    _item("Habanero Dart", 3, "HabaneroDart"),
    _with_salvage("Overdrive Serum", 3, "OverdriveSerum", Salvage("Heroic", 12)),
    _item("Phoenix Flame", 3, "PhoenixFlame"),
    _item("Reality Anchor", 3, "RealityAnchor"),
    _item("Revitalizing Swarm", 3, "RevitalizingSwarm"),
    _item("Symbiote Muffler", 3, "SymbioteMuffler"),
    _item("Zinger Protocol", 3, "ZingerProtocol"),
)
ITEMS_BY_ASSET: Mapping[AssetPath, CombatItem] = {
    item.resource.asset: item for item in ITEMS
}
COMBAT_ITEM_SECTIONS = tuple(
    Section(
        title=title,
        resources=tuple(item.resource for item in ITEMS if item.rarity == rarity),
    )
    for rarity, title in RARITY_TITLES.items()
)
