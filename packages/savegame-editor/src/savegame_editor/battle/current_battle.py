from collections.abc import Iterator, Mapping
from dataclasses import replace

from savegame_editor.battle.battle_hand import (
    NO_BATTLE,
    BattleCard,
    BattleHand,
    Pile,
    PlacedCard,
    opened_hand,
)
from savegame_editor.battle.special_cards import (
    SpecialCard,
    addable_cards,
    read_special_cards,
)
from savegame_editor.containers.kits import ObjectId
from savegame_editor.containers.object_ids import ids_in
from savegame_editor.containers.object_versions import LatestFields, latest_fields
from savegame_editor.containers.roster import HERO_LABELS
from savegame_editor.decks.owned_decks import OwnedCard, owned_cards
from savegame_editor.foundation.text_cut import cut_last
from savegame_editor.inventory.object_table import InventoryError
from savegame_editor.unreal_format.byte_reader import Reader

DECK_CLASS = "/Script/CodaGame.GameState_Deck"
GROUP_CLASS = "/Script/CodaGame.GameState_CodaInitiativeGroup"
ABILITY_CLASS = "/Script/CodaGame.GameState_CodaAbility"
UNIT_CLASS = "/Script/CodaGame.GameState_CodaUnit"
BATTLE_CLASS = "/Script/CodaGame.GameState_BattleData"
PILE_FIELDS: Mapping[Pile, str] = {
    "Hand": "Hand",
    "Draw pile": "Pile",
    "Discards": "Discards",
}


def _numbers(fields: LatestFields, name: str) -> tuple[ObjectId, ...]:
    return tuple(found.number for found in ids_in(fields.values.get(name, b"")))


def _live(history: bytes, class_name: str) -> Mapping[ObjectId, LatestFields]:
    return {
        number: fields
        for number, fields in latest_fields(history, class_name).items()
        if "bRemoved" not in fields.values
    }


def _decks_in_use(history: bytes) -> Iterator[ObjectId]:
    decks = _live(history, DECK_CLASS)
    for group in _live(history, GROUP_CLASS).values():
        for number in _numbers(group, "AbilityDeckID"):
            if number in decks:
                yield number


def _hero_card(number: ObjectId, owned: OwnedCard) -> BattleCard:
    return BattleCard(
        object_id=number,
        title=owned.card.title,
        owner=HERO_LABELS[owned.card.hero],
        effect=owned.effect_text,
        heroism_cost=owned.heroism_cost,
        heroism_gain=owned.heroism_gain,
    )


def _card(
    number: ObjectId, fields: LatestFields, owned: Mapping[ObjectId, OwnedCard]
) -> BattleCard:
    for source in _numbers(fields, "SourceObjectID"):
        if source in owned:
            return _hero_card(number, owned[source])

    ability = _asset_name(fields)
    unknown = SpecialCard(title=cut_last(ability, "_").after, owner="", effect="")
    special = read_special_cards().get(ability, unknown)

    return BattleCard(
        object_id=number,
        title=special.title,
        owner=special.owner,
        effect=special.effect,
    )


def _asset_name(fields: LatestFields) -> str:
    return cut_last(Reader(fields.values["MyTemplate"], 0).object_path(), ".").after


def fighters(history: bytes, deck: ObjectId) -> Mapping[str, ObjectId]:
    units = _live(history, UNIT_CLASS)

    return {
        _asset_name(units[member]): member
        for group in _live(history, GROUP_CLASS).values()
        if deck in _numbers(group, "AbilityDeckID")
        for member in _numbers(group, "GroupMemberIDs")
        if member in units
    }


def current_battle(history: bytes) -> BattleHand:
    for number in _decks_in_use(history):
        deck = latest_fields(history, DECK_CLASS)[number]
        abilities = latest_fields(history, ABILITY_CLASS)
        owned = owned_cards(history)

        hand = opened_hand(
            deck=number,
            most_in_hand=Reader(deck.values["MaxHandSize"], 0).int32(),
            placed=tuple(
                PlacedCard(card=_card(card, abilities[card], owned), pile=pile)
                for pile, field in PILE_FIELDS.items()
                for card in _numbers(deck, field)
            ),
        )

        return replace(hand, offered=addable_cards(fighters(history, number)))

    return NO_BATTLE


def battle_of(history: bytes, deck: ObjectId) -> ObjectId:
    groups = {
        number
        for number, group in _live(history, GROUP_CLASS).items()
        if deck in _numbers(group, "AbilityDeckID")
    }
    for battle, fields in _live(history, BATTLE_CLASS).items():
        if not groups.isdisjoint(_numbers(fields, "InitiativeOrder")):
            return battle

    raise InventoryError("the battle of this save is incomplete")
