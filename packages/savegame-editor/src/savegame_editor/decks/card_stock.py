from dataclasses import dataclass, replace

from savegame_editor.decks.card_catalogue import Card, read_cards
from savegame_editor.decks.owned_decks import NEW_CARD, OwnedCard
from savegame_editor.decks.wanted_deck import WantedDeck

MOST_COPIES = 99


@dataclass(frozen=True, slots=True)
class CardStock:
    card: Card
    recorded: int
    in_deck: int
    spares: tuple[OwnedCard, ...]
    added: int
    removed: tuple[OwnedCard, ...]
    is_found: bool
    was_found: bool
    modifications: tuple[str, ...] = ()

    @property
    def amount(self) -> int:
        return self.in_deck + len(self.spares) + self.added

    @property
    def lost_modifications(self) -> tuple[str, ...]:
        return tuple(
            owned.modification.title for owned in self.removed if owned.is_modified
        )


def _before(wanted: WantedDeck) -> tuple[OwnedCard, ...]:
    recorded = wanted.recorded

    return (*recorded.cards, *recorded.spares)


def stock_of(wanted: WantedDeck, card: Card) -> CardStock:
    before = [owned for owned in _before(wanted) if owned.card == card]
    in_deck = [held for held in wanted.cards if held.card == card]
    added = wanted.new_spares.count(card)
    was_found = card.ability in wanted.recorded.found
    spares = tuple(owned for owned in wanted.rest if owned.card == card)
    is_new = added > 0 or any(held.object_id is NEW_CARD for held in in_deck)

    return CardStock(
        card=card,
        recorded=len(before),
        in_deck=len(in_deck),
        spares=spares,
        added=added,
        removed=tuple(owned for owned in before if owned.object_id in wanted.removed),
        is_found=was_found or is_new,
        was_found=was_found,
        modifications=tuple(
            owned.modification.title
            for owned in (*in_deck, *spares)
            if owned.is_modified
        ),
    )


def card_stocks(wanted: WantedDeck) -> tuple[CardStock, ...]:
    hero = wanted.recorded.hero

    return tuple(stock_of(wanted, card) for card in read_cards() if card.hero == hero)


def _worth(owned: OwnedCard) -> int:
    return 2 * owned.is_modified + owned.is_upgraded


def _with_more(wanted: WantedDeck, stock: CardStock, more: int) -> WantedDeck:
    best = sorted(stock.removed, key=_worth, reverse=True)
    back = {owned.object_id for owned in best[:more]}
    fresh = more - len(back)

    return replace(
        wanted,
        removed=wanted.removed - back,
        new_spares=(
            *wanted.new_spares,
            *(
                [
                    stock.card,
                ]
                * fresh
            ),
        ),
    )


def _with_fewer(wanted: WantedDeck, stock: CardStock, fewer: int) -> WantedDeck:
    others = [card for card in wanted.new_spares if card != stock.card]
    dropped = min(fewer, stock.added)
    worst = sorted(stock.spares, key=_worth)
    gone = {
        owned.object_id
        for owned in worst[: fewer - dropped]
        if owned.object_id is not NEW_CARD
    }

    return replace(
        wanted,
        removed=wanted.removed | gone,
        new_spares=(
            *others,
            *(
                [
                    stock.card,
                ]
                * (stock.added - dropped)
            ),
        ),
    )


def with_amount(wanted: WantedDeck, card: Card, amount: int) -> WantedDeck:
    stock = stock_of(wanted, card)
    target = min(max(amount, stock.in_deck), MOST_COPIES)
    if target >= stock.amount:
        return _with_more(wanted, stock, target - stock.amount)

    return _with_fewer(wanted, stock, stock.amount - target)


def with_every_card(wanted: WantedDeck) -> WantedDeck:
    for stock in card_stocks(wanted):
        if not stock.is_found and not stock.card.is_legendary:
            wanted = with_amount(wanted, stock.card, 1)

    return wanted
