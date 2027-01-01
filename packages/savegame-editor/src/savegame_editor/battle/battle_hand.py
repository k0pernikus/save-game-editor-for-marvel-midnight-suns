from dataclasses import dataclass, replace
from typing import Literal

from savegame_editor.battle.special_cards import SpecialCard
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

    @property
    def is_new(self) -> bool:
        return self.object_id < 0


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
class AddedCard:
    object_id: ObjectId
    special: SpecialCard


@dataclass(frozen=True, slots=True)
class WantedHand:
    deck: ObjectId
    most_in_hand: int
    recorded: tuple[PlacedCard, ...]
    placed: tuple[PlacedCard, ...]
    added: tuple[AddedCard, ...] = ()
    offered: tuple[SpecialCard, ...] = ()

    def cards_in(self, pile: Pile) -> tuple[BattleCard, ...]:
        return tuple(placed.card for placed in self.placed if placed.pile == pile)

    def has_room_for(self, count: int, pile: Pile) -> bool:
        if pile != "Hand":
            return True

        return len(self.cards_in("Hand")) + count <= self.most_in_hand

    @property
    def has_room(self) -> bool:
        return self.has_room_for(1, "Hand")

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
            if not placed.card.is_new and before[placed.card.object_id] != placed.pile
        )

    @property
    def change_count(self) -> int:
        return len(self.moved_cards) + len(self.added)

    @property
    def changed_piles(self) -> frozenset[Pile]:
        moved = self.moved_cards
        piles: set[Pile] = {card.before for card in moved}
        if self.added:
            piles.add("Hand")

        return frozenset(piles).union(card.after for card in moved)


type BattleHand = WantedHand | NO_BATTLE


def opened_hand(
    deck: ObjectId, most_in_hand: int, placed: tuple[PlacedCard, ...]
) -> WantedHand:
    return WantedHand(
        deck=deck, most_in_hand=most_in_hand, recorded=placed, placed=placed
    )


def with_special_card(wanted: WantedHand, special: SpecialCard) -> WantedHand:
    if not wanted.has_room:
        return wanted

    lowest = min((added.object_id for added in wanted.added), default=0)
    object_id = ObjectId(lowest - 1)
    card = BattleCard(
        object_id=object_id,
        title=special.title,
        owner=special.owner,
        effect=special.effect,
    )

    return replace(
        wanted,
        placed=(*wanted.placed, PlacedCard(card=card, pile="Hand")),
        added=(*wanted.added, AddedCard(object_id=object_id, special=special)),
    )


def _without_new(wanted: WantedHand, card: BattleCard) -> WantedHand:
    return replace(
        wanted,
        placed=tuple(placed for placed in wanted.placed if placed.card != card),
        added=tuple(
            added for added in wanted.added if added.object_id != card.object_id
        ),
    )


def with_card_in(wanted: WantedHand, card: BattleCard, target: Pile) -> WantedHand:
    is_there = card in wanted.cards_in(target)
    is_full = target == "Hand" and not wanted.has_room
    if is_there or is_full:
        return wanted

    if card.is_new:
        return _without_new(wanted, card)

    others = [placed for placed in wanted.placed if placed.card != card]
    moved = replace(wanted, placed=(*others, PlacedCard(card=card, pile=target)))
    if moved.change_count == 0:
        return replace(wanted, placed=wanted.recorded)

    return moved
