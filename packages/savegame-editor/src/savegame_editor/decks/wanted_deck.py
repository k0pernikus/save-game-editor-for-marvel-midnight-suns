from dataclasses import dataclass, replace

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

    @property
    def changed_places(self) -> tuple[int, ...]:
        return tuple(
            place
            for place, card in enumerate(self.cards)
            if card != self.recorded.cards[place]
        )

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


def _with_place(wanted: WantedDeck, place: int, held: OwnedCard) -> WantedDeck:
    cards = (*wanted.cards[:place], held, *wanted.cards[place + 1 :])

    return replace(wanted, cards=cards)


def with_card(wanted: WantedDeck, place: int, card: Card) -> WantedDeck:
    if wanted.cards[place].card == card:
        return wanted

    recorded = wanted.recorded
    in_use = {held.object_id for held in wanted.cards}
    stock = [
        owned
        for owned in (recorded.cards[place], *recorded.cards, *recorded.spares)
        if owned.card == card and owned.object_id not in in_use
    ]
    if recorded.cards[place] in stock:
        return _with_place(wanted, place, recorded.cards[place])

    best = max(
        stock,
        key=lambda owned: (owned.is_upgraded, owned.is_modified),
        default=_new_card(card),
    )

    return _with_place(wanted, place, best)


def is_upgraded_in_save(wanted: WantedDeck, place: int) -> bool:
    held = wanted.cards[place]
    recorded = wanted.recorded

    return any(
        owned.object_id == held.object_id and owned.is_upgraded
        for owned in (*recorded.cards, *recorded.spares)
    )


def with_upgrade(wanted: WantedDeck, place: int, *, is_upgraded: bool) -> WantedDeck:
    if is_upgraded_in_save(wanted, place):
        return wanted

    held = replace(wanted.cards[place], is_upgraded=is_upgraded)

    return _with_place(wanted, place, held)


def with_every_upgrade(wanted: WantedDeck) -> WantedDeck:
    cards = tuple(replace(held, is_upgraded=True) for held in wanted.cards)

    return replace(wanted, cards=cards)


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
