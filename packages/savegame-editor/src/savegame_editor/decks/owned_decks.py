from collections.abc import Iterator, Mapping
from dataclasses import dataclass

from savegame_editor.containers.joined_heroes import HERO_CLASS
from savegame_editor.containers.kits import HeroName, ObjectId
from savegame_editor.containers.object_ids import id_property, ids_in, object_id_of
from savegame_editor.containers.object_versions import (
    LatestFields,
    latest_fields,
    object_versions,
)
from savegame_editor.containers.roster import HERO_LABELS, PLAYER_CLASS, roster_ids
from savegame_editor.decks.card_catalogue import Card, Modification, read_cards
from savegame_editor.foundation.text_cut import cut_last
from savegame_editor.inventory.inventory_versions import inventory_versions
from savegame_editor.unreal_format.byte_reader import Reader, int32_bytes, path_bytes
from savegame_editor.unreal_format.changed_map import (
    BY_PATH,
    ChangedMap,
    followed_by,
    read_changed_map,
)
from savegame_editor.unreal_format.property_bytes import flag_property

GEAR_CLASS = "/Script/CodaGame.GameState_Gear"
SLOTS = "/Game/Coda/Templates/Items/EquipmentSlots"
CARDS_IN_A_DECK = 8
DECK_FIELD = "EquippedItemMap"
FOUND_FIELD = "AbilityDataMap"
OWNED = flag_property("bOwned")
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


def owned_cards(gear: Mapping[ObjectId, LatestFields]) -> Iterator[OwnedCard]:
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


def _changed_maps(history: bytes, name: str) -> Mapping[ObjectId, ChangedMap]:
    maps: dict[ObjectId, ChangedMap] = {}
    for version in object_versions(history, (HERO_CLASS, PLAYER_CLASS)):
        for found in version.fields:
            if found.name == name:
                earlier = maps.get(version.object_id, ChangedMap(shape=BY_PATH))
                later = read_changed_map(history, found, BY_PATH)
                maps[version.object_id] = followed_by(earlier, later)

    return maps


def inventory_id(history: bytes) -> ObjectId:
    first = inventory_versions(history)[-1]

    return object_id_of(history, first.data_offset)


def owner_of(fields: LatestFields) -> ObjectId:
    nobody = id_property(ObjectId(0))

    return ids_in(fields.values.get("OwnerID", nobody))[0].number


def owned_decks(history: bytes) -> tuple[Deck, ...]:
    gear = latest_fields(history, GEAR_CLASS)
    cards = {card.object_id: card for card in owned_cards(gear)}
    collection = inventory_id(history)
    spares = [
        cards[number]
        for number, fields in gear.items()
        if number in cards and owner_of(fields) == collection
    ]
    slots = _changed_maps(history, DECK_FIELD)
    found = _changed_maps(history, FOUND_FIELD)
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
                .get(owner, ChangedMap(shape=BY_PATH))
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
