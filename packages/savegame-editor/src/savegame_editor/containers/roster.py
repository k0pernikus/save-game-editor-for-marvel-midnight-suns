from collections.abc import Mapping

from savegame_editor.containers.joined_heroes import HERO_CLASS, joined_heroes
from savegame_editor.containers.kits import PLAYER, HeroName, ObjectId
from savegame_editor.containers.object_ids import object_id_of
from savegame_editor.inventory.object_table import (
    NO_PREVIOUS_VERSION,
    GameObject,
    InventoryError,
    read_objects,
)
from savegame_editor.unreal_format.byte_reader import Reader
from savegame_editor.unreal_format.property_tags import find_property

PLAYER_CLASS = "/Script/CodaGame.GameState_CodaPlayerCharacter"
HERO_LABELS = {
    PLAYER: "The Hunter",
    HeroName("Character_HR_BLAD"): "Blade",
    HeroName("Character_HR_CPTA"): "Captain America",
    HeroName("Character_HR_CPTM"): "Captain Marvel",
    HeroName("Character_HR_DDPL"): "Deadpool",
    HeroName("Character_HR_DRST"): "Doctor Strange",
    HeroName("Character_HR_GHSR"): "Ghost Rider",
    HeroName("Character_HR_HULK"): "Hulk",
    HeroName("Character_HR_IRNM"): "Iron Man",
    HeroName("Character_HR_MAGK"): "Magik",
    HeroName("Character_HR_MRBS"): "Morbius",
    HeroName("Character_HR_NICO"): "Nico Minoru",
    HeroName("Character_HR_SRLW"): "Scarlet Witch",
    HeroName("Character_HR_SPDR"): "Spider-Man",
    HeroName("Character_HR_STRM"): "Storm",
    HeroName("Character_HR_VENM"): "Venom",
    HeroName("Character_HR_WLVR"): "Wolverine",
}


def _template_name(history: bytes, item: GameObject) -> HeroName:
    found = find_property(
        history, "TemplateName_DEBUG", item.data_offset, numbered=True
    )

    return HeroName(Reader(history, found.value_offset).string())


def hero_ids(history: bytes) -> Mapping[HeroName, ObjectId]:
    return {
        _template_name(history, item): object_id_of(history, item.data_offset)
        for item in read_objects(history)
        if item.previous_version == NO_PREVIOUS_VERSION
        and item.class_name == HERO_CLASS
    }


def known_heroes(history: bytes) -> frozenset[HeroName]:
    return frozenset(hero_ids(history))


def roster_ids(history: bytes) -> Mapping[HeroName, ObjectId]:
    joined = joined_heroes(history)
    players = [
        item
        for item in read_objects(history)
        if item.previous_version == NO_PREVIOUS_VERSION
        and item.class_name == PLAYER_CLASS
    ]
    if not players:
        raise InventoryError("the Hunter is missing in this save")

    recruited = {
        name: number for name, number in hero_ids(history).items() if number in joined
    }

    return recruited | {
        PLAYER: object_id_of(history, players[-1].data_offset),
    }


def roster_labels(history: bytes) -> tuple[str, ...]:
    present = roster_ids(history).keys()

    return tuple(label for hero, label in HERO_LABELS.items() if hero in present)
