from collections.abc import Iterator, Mapping
from dataclasses import replace

from savegame_editor.battle.battle_hand import (
    NO_BATTLE,
    BattleCard,
    BattleHand,
    Pile,
    PlacedCard,
    WantedHand,
    opened_hand,
    with_combo,
)
from savegame_editor.battle.battle_values import opened_values
from savegame_editor.battle.combo_edits import ABILITY_CLASS
from savegame_editor.battle.copied_cards import NO_HERO_CARD, copied_card
from savegame_editor.battle.fighters import GROUP_CLASS, battle_values, fighters
from savegame_editor.battle.hero_combos import COMBO, HeroCombo
from savegame_editor.battle.special_cards import (
    SpecialCard,
    addable_cards,
    read_special_cards,
)
from savegame_editor.containers.kits import ObjectId
from savegame_editor.containers.object_ids import ids_in
from savegame_editor.containers.object_versions import (
    LatestFields,
    latest_fields,
    object_versions,
)
from savegame_editor.containers.roster import HERO_LABELS
from savegame_editor.decks.owned_decks import OwnedCard, owned_cards
from savegame_editor.foundation.text_cut import cut_last
from savegame_editor.inventory.object_table import InventoryError
from savegame_editor.unreal_format.byte_reader import Reader, int32_bytes

DECK_CLASS = "/Script/CodaGame.GameState_Deck"
BATTLE_CLASS = "/Script/CodaGame.GameState_BattleData"
PILE_FIELDS: Mapping[Pile, str] = {
    "Hand": "Hand",
    "Draw pile": "Pile",
    "Played / Discarded": "Discards",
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
        modification=owned.special_effect,
        effect=owned.effect_text,
        heroism_cost=str(owned.heroism_cost),
        heroism_gain=str(owned.heroism_gain),
    )


def _card(
    number: ObjectId, fields: LatestFields, owned: Mapping[ObjectId, OwnedCard]
) -> BattleCard:
    for source in _numbers(fields, "SourceObjectID"):
        if source in owned:
            return _hero_card(number, owned[source])

    level = Reader(fields.values.get("AbilityLevel", int32_bytes(0)), 0).int32()
    copied = copied_card(number, _asset_path(fields), level=level)
    if copied is not NO_HERO_CARD:
        return _hero_card(number, copied)

    ability = _asset_name(fields)
    unknown = SpecialCard(title=cut_last(ability, "_").after, owner="", effect="")
    special = read_special_cards().get(ability, unknown)

    return BattleCard(
        object_id=number,
        title=special.title,
        owner=special.owner,
        effect=special.effect,
        heroism_cost=special.heroism_cost,
        heroism_gain=special.heroism_gain,
    )


def _asset_path(fields: LatestFields) -> str:
    return Reader(fields.values["MyTemplate"], 0).object_path()


def _asset_name(fields: LatestFields) -> str:
    return cut_last(_asset_path(fields), ".").after


def _combo(number: ObjectId, fields: LatestFields) -> HeroCombo:
    (first,) = _numbers(fields, "OwnerID")
    (second,) = _numbers(fields, "CasterID")

    return HeroCombo(card=number, first=first, second=second)


def _combos(history: bytes, hand: WantedHand) -> tuple[HeroCombo, ...]:
    abilities = latest_fields(history, ABILITY_CLASS)

    return tuple(
        _combo(placed.card.object_id, abilities[placed.card.object_id])
        for placed in hand.placed
        if _asset_name(abilities[placed.card.object_id]) == COMBO
    )


def _with_the_fight(history: bytes, hand: WantedHand) -> WantedHand:
    combos = _combos(history, hand)
    opened = replace(
        hand,
        offered=addable_cards(fighters(history, hand.deck)),
        values=opened_values(battle_values(history, hand.deck)),
        recorded_combos=combos,
        combos=combos,
    )
    for combo in combos:
        opened = with_combo(opened, combo)

    return opened


def _exhausted(history: bytes, deck: ObjectId) -> tuple[ObjectId, ...]:
    seen: dict[ObjectId, str] = {}
    abilities = _live(history, ABILITY_CLASS)
    for version in object_versions(history, (DECK_CLASS,)):
        for found in version.fields:
            if version.object_id == deck and found.name in PILE_FIELDS.values():
                numbers = ids_in(history[found.value_offset : found.end])
                seen |= dict.fromkeys((entry.number for entry in numbers), found.name)

    fields = latest_fields(history, DECK_CLASS)[deck]
    here = {
        number for name in PILE_FIELDS.values() for number in _numbers(fields, name)
    }

    return tuple(
        number for number in seen if number in abilities and number not in here
    )


def _piles(history: bytes, deck: ObjectId) -> Mapping[ObjectId, Pile]:
    fields = latest_fields(history, DECK_CLASS)[deck]
    stored: dict[ObjectId, Pile] = {
        number: pile
        for pile, name in PILE_FIELDS.items()
        for number in _numbers(fields, name)
    }
    gone: dict[ObjectId, Pile] = dict.fromkeys(_exhausted(history, deck), "Exhausted")

    return stored | gone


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
                for card, pile in _piles(history, number).items()
            ),
        )

        return _with_the_fight(history, hand)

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
