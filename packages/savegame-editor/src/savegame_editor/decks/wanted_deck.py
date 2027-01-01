from dataclasses import dataclass, replace
from random import Random

from savegame_editor.containers.kits import ObjectId
from savegame_editor.decks.card_catalogue import Card, Modification
from savegame_editor.decks.owned_decks import (
    NEW_CARD,
    NO_MODIFICATION,
    Deck,
    OwnedCard,
)


@dataclass(frozen=True, slots=True)
class WantedDeck:
    recorded: Deck
    cards: tuple[OwnedCard, ...]
    is_rest_upgraded: bool = False
    new_spares: tuple[Card, ...] = ()
    removed: frozenset[ObjectId] = frozenset()

    @property
    def changed_places(self) -> tuple[int, ...]:
        return tuple(
            place
            for place, card in enumerate(self.cards)
            if card != self.recorded.cards[place]
        )

    @property
    def rest(self) -> tuple[OwnedCard, ...]:
        held = {owned.object_id for owned in self.cards} | self.removed

        return tuple(
            owned
            for owned in (*self.recorded.cards, *self.recorded.spares)
            if owned.object_id not in held
        )

    @property
    def upgraded_rest(self) -> tuple[OwnedCard, ...]:
        if not self.is_rest_upgraded:
            return ()

        return tuple(owned for owned in self.rest if not owned.is_upgraded)

    @property
    def changed_stock(self) -> frozenset[Card]:
        recorded = (*self.recorded.cards, *self.recorded.spares)

        return frozenset(self.new_spares).union(
            owned.card for owned in recorded if owned.object_id in self.removed
        )

    @property
    def change_count(self) -> int:
        cards = len(self.changed_places) + len(self.upgraded_rest)

        return cards + len(self.changed_stock)

    @property
    def is_fully_upgraded(self) -> bool:
        is_rest_done = self.is_rest_upgraded or all(
            owned.is_upgraded for owned in self.rest
        )

        return is_rest_done and all(held.is_upgraded for held in self.cards)

    @property
    def plain_cards(self) -> tuple[Card, ...]:
        return tuple(held.card for held in self.cards)


def unchanged(deck: Deck) -> WantedDeck:
    return WantedDeck(recorded=deck, cards=deck.cards)


def _new_card(card: Card) -> OwnedCard:
    return OwnedCard(
        object_id=NEW_CARD,
        card=card,
        template=card.gear,
        is_upgraded=False,
        modification=NO_MODIFICATION,
    )


def _taken(wanted: WantedDeck, owned: OwnedCard) -> OwnedCard:
    is_upgraded = owned.is_upgraded or wanted.is_rest_upgraded

    return replace(owned, is_upgraded=is_upgraded)


def _with_place(wanted: WantedDeck, place: int, held: OwnedCard) -> WantedDeck:
    cards = (*wanted.cards[:place], held, *wanted.cards[place + 1 :])

    return replace(wanted, cards=cards)


def with_card(wanted: WantedDeck, place: int, card: Card) -> WantedDeck:
    if wanted.cards[place].card == card:
        return wanted

    recorded = wanted.recorded
    in_use = {held.object_id for held in wanted.cards} | wanted.removed
    stock = [
        owned
        for owned in (recorded.cards[place], *recorded.cards, *recorded.spares)
        if owned.card == card and owned.object_id not in in_use
    ]
    if recorded.cards[place] in stock:
        return _with_place(wanted, place, _taken(wanted, recorded.cards[place]))

    best = max(
        stock,
        key=lambda owned: (owned.is_upgraded, owned.is_modified),
        default=_new_card(card),
    )

    taken = _with_place(wanted, place, _taken(wanted, best))
    if best.object_id is not NEW_CARD or card not in wanted.new_spares:
        return taken

    first = wanted.new_spares.index(card)
    left = (*wanted.new_spares[:first], *wanted.new_spares[first + 1 :])

    return replace(taken, new_spares=left)


def with_upgrade(wanted: WantedDeck, place: int, *, is_upgraded: bool) -> WantedDeck:
    held = replace(wanted.cards[place], is_upgraded=is_upgraded)

    return _with_place(wanted, place, held)


def with_every_upgrade(wanted: WantedDeck) -> WantedDeck:
    cards = tuple(replace(held, is_upgraded=True) for held in wanted.cards)

    return replace(wanted, cards=cards, is_rest_upgraded=True)


def with_random_modifications(wanted: WantedDeck, random: Random) -> WantedDeck:
    return replace(
        wanted,
        cards=tuple(
            held
            if held.is_modified or not held.card.modifications
            else replace(held, modification=random.choice(held.card.modifications))
            for held in wanted.cards
        ),
    )


def modification_choices(wanted: WantedDeck, place: int) -> tuple[Modification, ...]:
    held = wanted.cards[place]
    fitting = (NO_MODIFICATION, *held.card.modifications)
    if held.modification in fitting:
        return fitting

    return (*fitting, held.modification)


def with_modification(
    wanted: WantedDeck, place: int, modification: Modification
) -> WantedDeck:
    held = replace(wanted.cards[place], modification=modification)

    return _with_place(wanted, place, held)
