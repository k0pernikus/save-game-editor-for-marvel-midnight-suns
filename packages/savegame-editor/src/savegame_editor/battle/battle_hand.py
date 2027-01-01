from dataclasses import dataclass, replace
from typing import Literal

from savegame_editor.containers.kits import ObjectId

type Pile = Literal["Hand", "Draw pile", "Discards"]
NO_BATTLE = sentinel("NO_BATTLE")


@dataclass(frozen=True, slots=True)
class BattleCard:
    object_id: ObjectId
    title: str
    owner: str
    effect: str = ""
    heroism_cost: int = 0
    heroism_gain: int = 0


@dataclass(frozen=True, slots=True)
class PlacedCard:
    card: BattleCard
    pile: Pile


@dataclass(frozen=True, slots=True)
class MovedCard:
    card: BattleCard
    before: Pile
    after: Pile


@dataclass(frozen=True, slots=True)
class WantedHand:
    deck: ObjectId
    most_in_hand: int
    recorded: tuple[PlacedCard, ...]
    placed: tuple[PlacedCard, ...]

    def cards_in(self, pile: Pile) -> tuple[BattleCard, ...]:
        return tuple(placed.card for placed in self.placed if placed.pile == pile)

    @property
    def has_room(self) -> bool:
        return len(self.cards_in("Hand")) < self.most_in_hand

    @property
    def moved_cards(self) -> tuple[MovedCard, ...]:
        before = {placed.card.object_id: placed.pile for placed in self.recorded}

        return tuple(
            MovedCard(
                card=placed.card,
                before=before[placed.card.object_id],
                after=placed.pile,
            )
            for placed in self.placed
            if before[placed.card.object_id] != placed.pile
        )

    @property
    def change_count(self) -> int:
        return len(self.moved_cards)

    @property
    def changed_piles(self) -> frozenset[Pile]:
        moved = self.moved_cards

        return frozenset(card.before for card in moved).union(
            card.after for card in moved
        )


type BattleHand = WantedHand | NO_BATTLE


def opened_hand(
    deck: ObjectId, most_in_hand: int, placed: tuple[PlacedCard, ...]
) -> WantedHand:
    return WantedHand(
        deck=deck, most_in_hand=most_in_hand, recorded=placed, placed=placed
    )


def with_card_in(wanted: WantedHand, card: BattleCard, target: Pile) -> WantedHand:
    is_there = card in wanted.cards_in(target)
    is_full = target == "Hand" and not wanted.has_room
    if is_there or is_full:
        return wanted

    others = [placed for placed in wanted.placed if placed.card != card]
    moved = replace(wanted, placed=(*others, PlacedCard(card=card, pile=target)))
    if moved.change_count == 0:
        return replace(wanted, placed=wanted.recorded)

    return moved
