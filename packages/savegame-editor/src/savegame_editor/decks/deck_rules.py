from collections.abc import Sequence

from savegame_editor.decks.card_catalogue import Card, CardKind

MOST_COPIES = 2
MOST_OF_A_KIND = 4
MOST_LEGENDARIES = 1
FITS = sentinel("FITS")
Refusal = str
Verdict = Refusal | FITS


def _count(cards: Sequence[Card], kind: CardKind) -> int:
    return sum(card.kind == kind for card in cards)


def verdict(deck: Sequence[Card], place: int, card: Card) -> Verdict:
    leaving = deck[place]
    if card == leaving:
        return FITS

    others = [
        *deck[:place],
        *deck[place + 1 :],
    ]
    if others.count(card) >= MOST_COPIES:
        return f"already {MOST_COPIES} in the deck"

    if _count(others, card.kind) >= MOST_OF_A_KIND:
        return f"already {MOST_OF_A_KIND} {card.kind}s"

    legendaries = sum(other.is_legendary for other in others)
    if card.is_legendary and legendaries >= MOST_LEGENDARIES:
        return f"already {MOST_LEGENDARIES} Legendary"

    if card.kind != leaving.kind and _count(others, leaving.kind) == 0:
        return f"replaces the last {leaving.kind}"

    return FITS
