from dataclasses import dataclass

from savegame_editor.decks.card_catalogue import CARD_KINDS, Card, CardKind, read_cards
from savegame_editor.decks.deck_rules import FITS, Verdict, verdict
from savegame_editor.decks.wanted_deck import WantedDeck


@dataclass(frozen=True, slots=True)
class CardOption:
    card: Card
    verdict: Verdict
    is_in_place: bool

    @property
    def title(self) -> str:
        if self.card.is_legendary:
            return f"{self.card.title}, Legendary"

        return self.card.title

    @property
    def label(self) -> str:
        if self.verdict is FITS:
            return self.title

        return f"{self.title} ({self.verdict})"


@dataclass(frozen=True, slots=True)
class CardGroup:
    kind: CardKind
    options: tuple[CardOption, ...]


def _verdict(
    wanted: WantedDeck, place: int, card: Card, *, is_unfound_offered: bool
) -> Verdict:
    if card.ability not in wanted.recorded.found and not is_unfound_offered:
        return "not found yet"

    return verdict(wanted.plain_cards, place, card)


def card_menu(
    wanted: WantedDeck, place: int, *, is_unfound_offered: bool
) -> tuple[CardGroup, ...]:
    cards = [card for card in read_cards() if card.hero == wanted.recorded.hero]

    return tuple(
        CardGroup(
            kind=kind,
            options=tuple(
                CardOption(
                    card=card,
                    verdict=_verdict(
                        wanted, place, card, is_unfound_offered=is_unfound_offered
                    ),
                    is_in_place=card == wanted.cards[place].card,
                )
                for card in cards
                if card.kind == kind
            ),
        )
        for kind in CARD_KINDS
    )


def has_unfound_cards(wanted: WantedDeck) -> bool:
    return any(
        card.hero == wanted.recorded.hero and card.ability not in wanted.recorded.found
        for card in read_cards()
    )


def deck_summary(wanted: WantedDeck) -> str:
    cards = wanted.plain_cards
    counts = [
        f"{kind}s: {sum(card.kind == kind for card in cards)}" for kind in CARD_KINDS
    ]
    legendaries = sum(card.is_legendary for card in cards)

    return "     ".join(
        [
            *counts,
            f"Legendary: {legendaries}",
        ]
    )
