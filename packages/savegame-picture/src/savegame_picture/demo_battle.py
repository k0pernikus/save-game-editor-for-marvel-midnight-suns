from dataclasses import replace

from savegame_editor.battle.battle_hand import (
    BattleCard,
    Pile,
    PlacedCard,
    WantedHand,
    opened_hand,
)
from savegame_editor.battle.battle_values import BattleValues, Fighter, opened_values
from savegame_editor.battle.special_cards import addable_cards
from savegame_editor.combat_items.equipment import EquippedItem, WantedEquipment
from savegame_editor.containers.kits import PLAYER, HeroName, ObjectId
from savegame_editor.containers.roster import HERO_LABELS
from savegame_editor.resources.combat_items import ITEMS
from savegame_picture.demo_heroes import DEMO_DECKS

MOST_IN_HAND = 12
MOST_HEALTH = 180
TEAM = (PLAYER, HeroName("Character_HR_BLAD"), HeroName("Character_HR_MAGK"))
TEAM_CARDS = {deck.hero: deck.cards for deck in DEMO_DECKS if deck.hero in TEAM}
PILES: tuple[Pile, ...] = ("Hand", "Draw pile", "Draw pile", "Played / Discarded")


def _placed(first_id: int, place: int, pile: Pile) -> PlacedCard:
    hero = TEAM[place % len(TEAM)]
    owned = TEAM_CARDS[hero][place // len(TEAM)]
    card = BattleCard(
        object_id=ObjectId(first_id + place),
        title=owned.card.title,
        owner=HERO_LABELS[hero],
        modification=owned.special_effect,
        effect=owned.effect_text,
        heroism_cost=str(owned.heroism_cost),
        heroism_gain=str(owned.heroism_gain),
    )

    return PlacedCard(card=card, pile=pile)


def demo_battle(first_id: int) -> WantedHand:
    placed = tuple(
        _placed(first_id, place, pile) for place, pile in enumerate(PILES * 3)
    )
    fighters = tuple(
        Fighter(
            object_id=ObjectId(first_id + len(placed) + number),
            name=HERO_LABELS[hero],
            health=MOST_HEALTH - 10 * number,
            most_health=MOST_HEALTH,
            block=0,
        )
        for number, hero in enumerate(TEAM)
    )
    values = BattleValues(
        counts={
            "Heroism": 4,
            "Card plays": 3,
            "Moves": 1,
            "Redraws": 2,
        },
        fighters=fighters,
    )

    return replace(
        opened_hand(ObjectId(first_id), MOST_IN_HAND, placed),
        offered=addable_cards(()),
        values=opened_values(values),
    )


def demo_equipment(first_id: int) -> WantedEquipment:
    equipped = tuple(
        EquippedItem(gear=ObjectId(first_id + number), asset=item.resource.asset)
        for number, item in enumerate(ITEMS[:3])
    )

    return WantedEquipment(recorded=equipped, current=equipped, offered=ITEMS)
