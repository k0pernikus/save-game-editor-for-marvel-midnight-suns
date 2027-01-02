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
from savegame_editor.containers.kits import ObjectId
from savegame_editor.resources.combat_items import ITEMS

MOST_IN_HAND = 12
MOST_HEALTH = 180
TEAM = ("The Hunter", "Blade", "Magik")
PILES: tuple[Pile, ...] = ("Hand", "Draw pile", "Draw pile", "Played / Discarded")


def _placed(number: int, pile: Pile) -> PlacedCard:
    card = BattleCard(
        object_id=ObjectId(number),
        title=f"Card {number}",
        owner=TEAM[number % len(TEAM)],
        effect="Chain 2. Draw a card.",
        heroism_cost="0",
        heroism_gain="1",
    )

    return PlacedCard(card=card, pile=pile)


def demo_battle(first_id: int) -> WantedHand:
    placed = tuple(
        _placed(first_id + number, pile) for number, pile in enumerate(PILES * 3)
    )
    fighters = tuple(
        Fighter(
            object_id=ObjectId(first_id + len(placed) + number),
            name=name,
            health=MOST_HEALTH - 10 * number,
            most_health=MOST_HEALTH,
            block=0,
        )
        for number, name in enumerate(TEAM)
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
