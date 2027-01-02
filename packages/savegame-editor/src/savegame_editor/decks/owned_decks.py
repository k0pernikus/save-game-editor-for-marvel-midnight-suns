from collections.abc import Iterator, Mapping
from dataclasses import dataclass

from savegame_editor.containers.hero_maps import (
    EMPTY_MAP,
    EQUIPPED_FIELD,
    FOUND_FIELD,
    OWNED,
    SLOTS,
    hero_maps,
)
from savegame_editor.containers.kits import HeroName, ObjectId
from savegame_editor.containers.object_ids import id_property, ids_in, object_id_of
from savegame_editor.containers.object_versions import (
    LatestFields,
    latest_fields,
)
from savegame_editor.containers.roster import HERO_LABELS, roster_ids
from savegame_editor.decks.card_catalogue import (
    Card,
    CardEffect,
    Modification,
    read_cards,
)
from savegame_editor.foundation.text_cut import cut_last
from savegame_editor.inventory.inventory_versions import inventory_versions
from savegame_editor.unreal_format.byte_reader import Reader, int32_bytes, path_bytes

GEAR_CLASS = "/Script/CodaGame.GameState_Gear"
CARDS_IN_A_DECK = 8
NO_MODIFICATION = Modification(title="No modification", path="None")
NEW_CARD = sentinel("NEW_CARD")


@dataclass(frozen=True, slots=True)
class OwnedCard:
    object_id: ObjectId | NEW_CARD
    card: Card
    template: str
    is_upgraded: bool
    modification: Modification

    @property
    def is_modified(self) -> bool:
        return self.modification != NO_MODIFICATION

    @property
    def special_effect(self) -> str:
        if not self.is_modified:
            return ""

        return self.modification.title

    @property
    def effect(self) -> CardEffect:
        if self.is_upgraded:
            return self.card.upgraded

        return self.card.plain

    @property
    def heroism_cost(self) -> int:
        change = self.modification.effect

        return max(self.effect.heroism_cost + change.heroism_cost, 0)

    @property
    def heroism_gain(self) -> int:
        change = self.modification.effect

        return max(self.effect.heroism_gain + change.heroism_gain, 0)

    @property
    def effect_text(self) -> str:
        if not self.is_modified:
            return self.effect.text

        modified = self.modification.effect.text or self.modification.title

        return f"{self.effect.text} {modified}"


@dataclass(frozen=True, slots=True)
class Deck:
    hero: HeroName
    owner: ObjectId
    cards: tuple[OwnedCard, ...]
    spares: tuple[OwnedCard, ...]
    found: frozenset[str]


def slot_key(place: int) -> bytes:
    slot = f"EquipmentSlot_Card{place + 1}"

    return path_bytes(f"{SLOTS}/{slot}.{slot}")


def _modification(data: bytes, known: Mapping[str, Modification]) -> Modification:
    path = Reader(data, 0).object_path()
    if path == NO_MODIFICATION.path:
        return NO_MODIFICATION

    return known.get(path, Modification(title=cut_last(path, ".").after, path=path))


def _owned_card(
    object_id: ObjectId,
    fields: LatestFields,
    card: Card,
    known: Mapping[str, Modification],
) -> OwnedCard:
    level = fields.values.get("ItemLevel", int32_bytes(0))
    applied = fields.values.get("TrainingTacticalMod", path_bytes("None"))

    return OwnedCard(
        object_id=object_id,
        card=card,
        template=Reader(fields.values["MyTemplate"], 0).object_path(),
        is_upgraded=Reader(level, 0).int32() > 0,
        modification=_modification(applied, known),
    )


def _owned_cards(gear: Mapping[ObjectId, LatestFields]) -> Iterator[OwnedCard]:
    cards = {path_bytes(card.ability): card for card in read_cards()}
    known = {
        modification.path: modification
        for card in cards.values()
        for modification in card.modifications
    }
    for number, fields in gear.items():
        abilities = fields.values["GrantedAbilities"]
        start = abilities.find(b"/Ability_HR_")
        folder = abilities.rfind(b"\xff\xff\xff\xff", 0, max(start, 0))
        if folder == -1 or "bRemoved" in fields.values:
            continue

        reader = Reader(abilities, folder)
        reader.object_path()
        ability = abilities[folder : reader.offset]
        if ability in cards:
            yield _owned_card(number, fields, cards[ability], known)


def inventory_id(history: bytes) -> ObjectId:
    first = inventory_versions(history)[-1]

    return object_id_of(history, first.data_offset)


def _owner(fields: LatestFields) -> ObjectId:
    nobody = id_property(ObjectId(0))

    return ids_in(fields.values.get("OwnerID", nobody))[0].number


def owned_cards(history: bytes) -> Mapping[ObjectId, OwnedCard]:
    gear = latest_fields(history, GEAR_CLASS)

    return {
        card.object_id: card
        for card in _owned_cards(gear)
        if card.object_id is not NEW_CARD
    }


def owned_decks(history: bytes) -> tuple[Deck, ...]:
    gear = latest_fields(history, GEAR_CLASS)
    cards = owned_cards(history)
    collection = inventory_id(history)
    spares = [
        cards[number]
        for number, fields in gear.items()
        if number in cards and _owner(fields) == collection
    ]
    slots = hero_maps(history, EQUIPPED_FIELD)
    found = hero_maps(history, FOUND_FIELD)
    heroes = roster_ids(history)
    decks: list[Deck] = []
    for hero in HERO_LABELS:
        if hero not in heroes or heroes[hero] not in slots:
            continue

        owner = heroes[hero]
        entries = slots[owner].entries
        held = [
            ids_in(entries[slot_key(place)])[0].number
            for place in range(CARDS_IN_A_DECK)
            if slot_key(place) in entries
        ]
        in_deck = tuple(cards[number] for number in held if number in cards)
        if len(in_deck) == CARDS_IN_A_DECK:
            abilities = (
                (found)  # well-actually: multi-line
                .get(owner, EMPTY_MAP)
                .entries
            )
            decks.append(
                Deck(
                    hero=hero,
                    owner=owner,
                    cards=in_deck,
                    spares=tuple(card for card in spares if card.card.hero == hero),
                    found=frozenset(
                        card.ability
                        for card in read_cards()
                        if OWNED in abilities.get(path_bytes(card.ability), b"")
                    ),
                )
            )

    return tuple(decks)
