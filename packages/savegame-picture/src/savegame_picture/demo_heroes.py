from dataclasses import replace

from savegame_editor.containers.kits import PLAYER, HeroName, ObjectId
from savegame_editor.decks.card_catalogue import Card, CardKind, read_cards
from savegame_editor.decks.owned_decks import NO_MODIFICATION, Deck, OwnedCard
from savegame_editor.hero_stats.combat_bonuses import (
    WITHOUT_BONUS,
    read_combat_bonuses,
)
from savegame_editor.hero_stats.stat_rules import (
    NO_BALANCE,
    NO_FRIENDSHIP,
    Balance,
    Friendship,
    HeroStats,
)

KINDS: tuple[CardKind, ...] = ("Attack", "Skill", "Heroic")
DECK_PLACES: tuple[CardKind, ...] = (
    "Attack",
    "Attack",
    "Skill",
    "Skill",
    "Heroic",
    "Heroic",
    "Attack",
    "Skill",
)
HEROES = (
    PLAYER,
    HeroName("Character_HR_BLAD"),
    HeroName("Character_HR_CPTM"),
    HeroName("Character_HR_DRST"),
    HeroName("Character_HR_IRNM"),
    HeroName("Character_HR_MAGK"),
    HeroName("Character_HR_SPDR"),
)
NOBODY = ObjectId(0)
UPGRADED_PLACES = {
    0,
    2,
    4,
    5,
}
MODIFIED_PLACES = {
    0,
    3,
}


def _known_cards(hero: HeroName, kind: CardKind) -> list[Card]:
    return [
        card
        for card in read_cards()
        if (card.hero, card.kind) == (hero, kind) and not card.is_legendary
    ]


def _owned(card: Card, place: int) -> OwnedCard:
    is_modified = place in MODIFIED_PLACES and card.modifications

    return OwnedCard(
        object_id=ObjectId(place + 1),
        card=card,
        template=card.gear,
        is_upgraded=place in UPGRADED_PLACES,
        modification=card.modifications[0] if is_modified else NO_MODIFICATION,
    )


def _demo_deck(hero: HeroName) -> Deck:
    cards = {kind: _known_cards(hero, kind) for kind in KINDS}
    picked = [
        cards[kind][DECK_PLACES[:place].count(kind) % len(cards[kind])]
        for place, kind in enumerate(DECK_PLACES)
    ]

    return Deck(
        hero=hero,
        owner=NOBODY,
        cards=tuple(_owned(card, place) for place, card in enumerate(picked)),
        spares=(),
        found=frozenset(card.ability for card in picked),
    )


def _demo_stats(hero: HeroName) -> HeroStats:
    stats = HeroStats(
        hero=hero,
        object_id=NOBODY,
        level=12,
        experience=0,
        bonuses={
            "Crit": 10,
            "Strength": 12,
            "Resilience": 4,
        },
        balance=NO_BALANCE,
        friendship=Friendship(object_id=NOBODY, level=2, points=18, prestige=0),
        combat_bonus=WITHOUT_BONUS,
    )
    if hero != PLAYER:
        return stats

    return replace(
        stats,
        balance=Balance(object_id=NOBODY, value=45),
        friendship=NO_FRIENDSHIP,
        combat_bonus=read_combat_bonuses()[0],
    )


DEMO_DECKS = tuple(_demo_deck(hero) for hero in HEROES)
DEMO_STATS = tuple(_demo_stats(hero) for hero in HEROES)
