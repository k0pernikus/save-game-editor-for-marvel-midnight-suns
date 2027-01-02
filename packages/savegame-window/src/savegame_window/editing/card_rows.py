from collections.abc import Iterable
from dataclasses import dataclass

from savegame_editor.containers.kits import HeroName
from savegame_editor.containers.roster import HERO_LABELS
from savegame_editor.decks.card_catalogue import CardEffect
from savegame_editor.decks.card_stock import CardStock, card_stocks
from savegame_editor.decks.wanted_deck import WantedDeck
from savegame_window.editing.card_line import card_line
from savegame_window.editing.card_menu import marked_title

CHALLENGE_REWARD = "Reward of the hero's own challenge."


@dataclass(frozen=True, slots=True)
class CardFilter:
    text: str = ""
    only_missing: bool = False
    shows_upgraded: bool = False


def _amount_text(stock: CardStock) -> str:
    if stock.amount != stock.recorded:
        return f"{stock.amount} (was {stock.recorded})"

    if not stock.is_found:
        return ""

    return str(stock.amount)


def _in_deck_text(stock: CardStock) -> str:
    if stock.in_deck == 0:
        return ""

    return str(stock.in_deck)


@dataclass(frozen=True, slots=True)
class CardRow:
    hero: HeroName
    stock: CardStock
    effect: CardEffect

    @property
    def key(self) -> str:
        return self.stock.card.ability

    @property
    def texts(self) -> tuple[str, ...]:
        stock = self.stock
        kind = "Legendary" if stock.card.is_legendary else stock.card.kind

        return (
            marked_title(stock.card),
            kind,
            _amount_text(stock),
            _in_deck_text(stock),
            ", ".join(dict.fromkeys(stock.modifications)),
            self.effect.text,
            str(self.effect.heroism_cost),
            str(self.effect.heroism_gain),
        )

    @property
    def about(self) -> str:
        line = card_line(marked_title(self.stock.card), self.effect)
        if self.stock.card.is_legendary and not self.stock.is_found:
            return f"{line} {CHALLENGE_REWARD}"

        return line


@dataclass(frozen=True, slots=True)
class HeroCards:
    hero: HeroName
    found: int
    known: int
    rows: tuple[CardRow, ...]

    @property
    def title(self) -> str:
        return HERO_LABELS[self.hero]


def _is_wanted(row: CardRow, wanted: CardFilter) -> bool:
    if wanted.only_missing and row.stock.was_found:
        return False

    found_in = (
        (" ")  # well-actually: multi-line
        .join((HERO_LABELS[row.hero], *row.texts))
        .casefold()
    )
    words = wanted.text.casefold()

    return all(word in found_in for word in words.split())


def _hero_cards(deck: WantedDeck, wanted: CardFilter) -> HeroCards:
    hero = deck.recorded.hero
    stocks = card_stocks(deck)
    rows = [
        CardRow(
            hero=hero,
            stock=stock,
            effect=stock.card.upgraded if wanted.shows_upgraded else stock.card.plain,
        )
        for stock in stocks
    ]

    return HeroCards(
        hero=hero,
        found=sum(stock.is_found for stock in stocks),
        known=len(stocks),
        rows=tuple(row for row in rows if _is_wanted(row, wanted)),
    )


def card_inventory(
    decks: Iterable[WantedDeck], wanted: CardFilter
) -> tuple[HeroCards, ...]:
    every = [_hero_cards(deck, wanted) for deck in decks]

    return tuple(cards for cards in every if cards.rows)


def what_gets_lost(decks: Iterable[WantedDeck]) -> str:
    lost = [
        f"{HERO_LABELS[deck.recorded.hero]}'s {stock.card.title} with {title}"
        for deck in decks
        if deck.removed
        for stock in card_stocks(deck)
        for title in stock.lost_modifications
    ]
    if not lost:
        return ""

    return f"Modified cards you lose: {', '.join(lost)}"
