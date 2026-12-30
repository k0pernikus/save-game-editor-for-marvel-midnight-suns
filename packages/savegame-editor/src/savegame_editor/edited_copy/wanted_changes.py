from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

from savegame_editor.decks.wanted_deck import WantedDeck
from savegame_editor.hero_stats.stat_rules import WantedStats
from savegame_editor.resources.resource import ResourceName

ContainerContents = Literal["kept", "shuffled"]
CardModifications = Literal["kept", "repaired"]


@dataclass(frozen=True, slots=True)
class WantedChanges:
    amounts: Mapping[ResourceName, int]
    contents: ContainerContents
    decks: tuple[WantedDeck, ...]
    stats: tuple[WantedStats, ...]
    modifications: CardModifications

    @property
    def count(self) -> int:
        shuffles = 1 if self.contents == "shuffled" else 0
        repairs = 1 if self.modifications == "repaired" else 0
        stats = sum(hero.change_count for hero in self.stats)
        cards = sum(deck.change_count for deck in self.decks)

        return len(self.amounts) + shuffles + repairs + cards + stats
