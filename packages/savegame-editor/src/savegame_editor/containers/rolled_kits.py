from collections.abc import Collection
from dataclasses import dataclass, replace
from random import Random

from savegame_editor.containers.kits import (
    PLAYER,
    HeroName,
    Kit,
    KitObject,
    ObjectId,
    kit_of,
)
from savegame_editor.containers.loot import Card, read_loot
from savegame_editor.containers.nested_text import with_text
from savegame_editor.containers.object_ids import id_property, ids_in
from savegame_editor.containers.regions import RegionName
from savegame_editor.foundation.text_cut import cut_last
from savegame_editor.inventory.asset_path import AssetPath, asset_in
from savegame_editor.unreal_format.byte_reader import (
    INT32_SIZE,
    Reader,
    int32_bytes,
    string_bytes,
)
from savegame_editor.unreal_format.property_tags import (
    GUID_SIZE,
    find_property,
    with_value,
)

ITEMS = "/Game/Coda/Templates/Items"
CURRENCIES = f"{ITEMS}/Resources/Currencies"
ARTIFACTS = "/Game/Coda/Environment/Strategy/Collectibles/Artifacts"
ARTIFACT_NAMES = "/Game/Coda/Templates/TextLibraries/Artifacts"
ARTIFACT_KINDS = ("Bowl", "Knife", "Necklace", "Wand", "Book")
FEWEST_HEROES = 3
MOST_HEROES = 5
UPGRADES_PER_CARD = 2
OPERATIONS_PER_REQUIREMENT = 4
ANYONE = ObjectId(0)


@dataclass(frozen=True, slots=True)
class Progress:
    team: Collection[HeroName]
    regions: Collection[RegionName]


@dataclass(frozen=True, slots=True)
class Range:
    lowest: int
    highest: int

    def roll(self, chance: Random) -> int:
        return chance.randint(self.lowest, self.highest)


@dataclass(frozen=True, slots=True)
class CardRarities:
    options: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class Tier:
    essence: Range
    intel: Range
    cards: tuple[CardRarities, ...]


TIERS = (
    Tier(
        essence=Range(20, 28),
        intel=Range(11, 20),
        cards=(
            CardRarities((0,)),
            CardRarities((0,)),
            CardRarities((0,)),
            CardRarities((0, 0, 1)),
        ),
    ),
    Tier(
        essence=Range(35, 45),
        intel=Range(17, 25),
        cards=(
            CardRarities((1,)),
            CardRarities((1,)),
            CardRarities((0, 1)),
            CardRarities((0, 0, 1)),
        ),
    ),
    Tier(
        essence=Range(55, 70),
        intel=Range(25, 35),
        cards=(
            CardRarities((2,)),
            CardRarities((1, 2)),
            CardRarities((0, 1)),
            CardRarities((0, 1)),
        ),
    ),
    Tier(
        essence=Range(80, 100),
        intel=Range(35, 50),
        cards=(
            CardRarities((3,)),
            CardRarities((2,)),
            CardRarities((1, 2)),
            CardRarities((0, 1, 2)),
        ),
    ),
)
NAME_PARTS = {
    "NameAdjectiveIndex": Range(0, 18),
    "NamePrimaryIndex": Range(0, 1),
    "NameAffixIndex": Range(0, 9),
    "NameAffixAdjectiveIndex": Range(0, 15),
    "NameProperNounIndex": Range(0, 15),
}


def _with_field(data: bytes, name: str, value: bytes) -> bytes:
    return with_value(data, find_property(data, name, 0, numbered=True), value)


def _object_value(path: str) -> bytes:
    return int32_bytes(-1) + string_bytes(path) + int32_bytes(0) + int32_bytes(0)


def _path_in(data: bytes, field: str, marker: str) -> str:
    found = find_property(data, field, 0, numbered=True)
    start = data.index(marker.encode(), found.value_offset, found.end)

    return Reader(data, start - INT32_SIZE).string()


def _with_amount(data: bytes, path: str, amount: int) -> bytes:
    found = find_property(data, "ExamineResources", 0, numbered=True)
    text = string_bytes(path)
    position = data.index(text, found.value_offset, found.end)
    start = position + len(text) + 2 * INT32_SIZE

    return data[:start] + int32_bytes(amount) + data[start + INT32_SIZE :]


def _asset_name(path: str) -> str:
    return cut_last(path, ".").after


def _rolled_card(example: KitObject, card: Card, chance: Random) -> KitObject:
    upgrades = read_loot().upgrades[card.kind].paths
    chosen = chance.sample(upgrades, UPGRADES_PER_CARD)
    fields = {
        "GearCategory": _object_value(
            asset_in(f"{ITEMS}/Gear/Categories", asset=f"GearCategory_{card.kind}")
        ),
        "Rarity": _object_value(
            asset_in(f"{ITEMS}/Rarities", asset=f"Rarity{card.rarity}")
        ),
        "MyTemplate": _object_value(card.gear),
        "TemplateName_DEBUG": string_bytes(_asset_name(card.gear)) + int32_bytes(0),
        "TrainingTacticalModOptions": int32_bytes(len(chosen))
        + b"".join(_object_value(path) for path in chosen),
    }
    old_ability = _path_in(example.data, "GrantedAbilities", "/Game/")
    data = with_text(example.data, old_ability, card.ability)
    for name, value in fields.items():
        data = _with_field(data, name, value)

    return replace(example, data=data)


def _rolled_squad(
    tier: Tier, available: Collection[Card], chance: Random
) -> tuple[HeroName, ...]:
    first_rarity = tier.cards[0].options[0]
    leaders = sorted({card.hero for card in available if card.rarity == first_rarity})
    leader = chance.choice(leaders)
    others = sorted(
        {card.hero for card in available}
        - {
            leader,
        }
    )
    companions = min(chance.randint(FEWEST_HEROES, MOST_HEROES) - 1, len(others))

    return (leader, *chance.sample(others, companions))


def _rolled_cards(
    tier: Tier,
    squad: tuple[HeroName, ...],
    available: Collection[Card],
    chance: Random,
) -> tuple[Card, ...]:
    rolled: list[Card] = []
    for number, slot in enumerate(tier.cards):
        wanted = squad[:1] if number == 0 else squad
        rarity = chance.choice(slot.options)
        unused = [card for card in available if card not in rolled]
        fitting = [card for card in unused if card.rarity == rarity]
        rolled.append(chance.choice([card for card in fitting if card.hero in wanted]))

    return tuple(rolled)


def _with_heroes(data: bytes, ids: Collection[ObjectId]) -> bytes:
    field = "PossibleCharactersToReceiveLoot"
    entries = b"".join(id_property(number) for number in ids)
    value = b"".join(
        [
            int32_bytes(len(ids)),
            string_bytes(field),
            int32_bytes(0),
            string_bytes("StructProperty"),
            int32_bytes(0),
            int32_bytes(len(entries)),
            int32_bytes(0),
            string_bytes("StateObjectID"),
            int32_bytes(0),
            bytes(GUID_SIZE + 1),
            entries,
        ]
    )

    return _with_field(data, field, value)


def _rolled_coil(
    kit: Kit, tier: Tier, team: Collection[HeroName], chance: Random
) -> Kit:
    available = [card for card in read_loot().cards if card.hero in team]
    squad = _rolled_squad(tier, available, chance)
    cards = _rolled_cards(tier, squad, available, chance)
    heroes = {ObjectId(number): hero for number, hero in enumerate(squad, 1)}
    coil = replace(kit.objects[0], data=_with_heroes(kit.objects[0].data, heroes))
    rolled = [
        _rolled_card(example, card, chance)
        for example, card in zip(kit.objects[1:], cards, strict=True)
    ]

    return Kit(objects=(coil, *rolled), heroes=heroes)


def _rolled_artifact(kit: Kit, rarity: int, chance: Random) -> Kit:
    kind = chance.choice(ARTIFACT_KINDS)
    item = kit.objects[0]
    names = _path_in(item.data, "ArtifactType", ARTIFACT_NAMES)
    collectable = _path_in(item.data, "ArtifactType", ARTIFACTS)
    asset = f"Collectable_Artifact_{kind}_Rarity{rarity}"
    library = asset_in(ARTIFACT_NAMES, asset=f"TextLibrary_Artifact_Names_{kind}")
    data = with_text(item.data, names, library)
    data = with_text(data, collectable, asset_in(ARTIFACTS, asset=asset))
    for essence in ("Attack", "Heroic", "Skill"):
        path = asset_in(CURRENCIES, asset=f"Currency_Crafting_{essence}")
        data = _with_amount(data, path, TIERS[rarity].essence.roll(chance))

    for name, options in NAME_PARTS.items():
        data = _with_field(data, name, int32_bytes(options.roll(chance)))

    return replace(kit, objects=(replace(item, data=data),))


def _with_required_hero(data: bytes, hero: ObjectId) -> bytes:
    slots = find_property(data, "GeneratedJobSlots", 0, numbered=True)
    found = ids_in(data[slots.value_offset : slots.end])[-1]
    start = slots.value_offset + found.offset

    return data[:start] + int32_bytes(hero) + data[start + INT32_SIZE :]


def _rolled_requirement(heroes: Collection[ObjectId], chance: Random) -> ObjectId:
    if not heroes or chance.randrange(OPERATIONS_PER_REQUIREMENT) > 0:
        return ANYONE

    return chance.choice(sorted(heroes))


def _rolled_operation(
    item: KitObject, operation: str, heroes: Collection[ObjectId], chance: Random
) -> KitObject:
    if not item.class_name.endswith("GameState_HeroOp"):
        return item

    data = _with_field(item.data, "HeroOpNarrative", _object_value(operation))
    located = _with_field(data, "SelectedLocationIndex", int32_bytes(0))
    required = _rolled_requirement(heroes, chance)

    return replace(item, data=_with_required_hero(located, required))


def _rolled_cache(kit: Kit, rarity: int, progress: Progress, chance: Random) -> Kit:
    cache, *contents = kit.objects
    intel = asset_in(CURRENCIES, asset="Currency_Intel")
    amount = TIERS[rarity].intel.roll(chance)
    reachable = [
        operation.path
        for operation in read_loot().operations
        if operation.region in progress.regions
    ]
    operations = chance.sample(reachable, len(contents))
    fighters = {card.hero for card in read_loot().cards if card.hero in progress.team}
    companions = sorted(
        fighters
        - {
            PLAYER,
        }
    )
    heroes = {ObjectId(number): hero for number, hero in enumerate(companions, 1)}
    rolled = [
        _rolled_operation(item, operation, heroes, chance)
        for item, operation in zip(contents, operations, strict=True)
    ]

    return Kit(
        objects=(
            replace(cache, data=_with_amount(cache.data, intel, amount)),
            *rolled,
        ),
        heroes=heroes,
    )


def rolled_kit(container: AssetPath, progress: Progress, chance: Random) -> Kit:
    kit = kit_of(container)
    rarity = int(container[-1])
    match cut_last(_asset_name(container), "_").before:
        case "Artifact_Mystic":
            return _rolled_artifact(kit, rarity, chance)
        case "Artifact_Tactics":
            return _rolled_cache(kit, rarity, progress, chance)
        case _:
            return _rolled_coil(
                kit,
                TIERS[rarity],
                {
                    *progress.team,
                    PLAYER,
                },
                chance,
            )
