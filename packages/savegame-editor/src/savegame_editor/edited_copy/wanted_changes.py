from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Literal

from savegame_editor.battle.battle_hand import NO_BATTLE, BattleHand
from savegame_editor.combat_items.equipment import WantedEquipment
from savegame_editor.decks.wanted_deck import WantedDeck
from savegame_editor.hero_stats.stat_rules import WantedStats
from savegame_editor.hunter_gear.wanted_gear import WantedGear
from savegame_editor.paintings.gallery import WantedGallery
from savegame_editor.resources.resource import ResourceName
from savegame_editor.room_upgrades.wanted_upgrades import WantedUpgrades
from savegame_editor.wardrobe.wanted_wardrobe import WantedWardrobe

ContainerContents = Literal["kept", "shuffled"]


@dataclass(frozen=True, slots=True)
class WantedChanges:
    amounts: Mapping[ResourceName, int]
    contents: ContainerContents
    decks: tuple[WantedDeck, ...]
    stats: tuple[WantedStats, ...]
    gallery: WantedGallery = field(default_factory=WantedGallery)
    upgrades: WantedUpgrades = field(default_factory=WantedUpgrades)
    wardrobe: WantedWardrobe = field(default_factory=WantedWardrobe)
    hand: BattleHand = NO_BATTLE
    equipment: WantedEquipment = field(default_factory=WantedEquipment)
    gear: WantedGear = field(default_factory=WantedGear)

    @property
    def count(self) -> int:
        shuffles = 1 if self.contents == "shuffled" else 0
        stats = sum(hero.change_count for hero in self.stats)
        cards = sum(deck.change_count for deck in self.decks)
        rooms = self.gallery.change_count + self.upgrades.change_count
        worn = self.wardrobe.change_count + len(self.gear.changed)
        heroes = cards + stats + worn
        moved = 0 if self.hand is NO_BATTLE else self.hand.change_count

        items = len(self.amounts) + len(self.equipment.changed)

        return items + shuffles + heroes + rooms + moved
