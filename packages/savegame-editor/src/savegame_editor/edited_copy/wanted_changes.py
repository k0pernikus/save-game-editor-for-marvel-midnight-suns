from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

from savegame_editor.decks.wanted_deck import WantedDeck
from savegame_editor.resources.resource import ResourceName

ContainerContents = Literal["kept", "shuffled"]


@dataclass(frozen=True, slots=True)
class WantedChanges:
    amounts: Mapping[ResourceName, int]
    contents: ContainerContents
    decks: tuple[WantedDeck, ...]

    @property
    def count(self) -> int:
        shuffles = 1 if self.contents == "shuffled" else 0
        places = sum(len(deck.changed_places) for deck in self.decks)

        return len(self.amounts) + shuffles + places
