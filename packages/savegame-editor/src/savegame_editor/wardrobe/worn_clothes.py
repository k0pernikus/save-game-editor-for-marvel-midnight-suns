from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from typing import Literal

from savegame_editor.containers.joined_heroes import HERO_CLASS
from savegame_editor.containers.kits import PLAYER, HeroName, ObjectId
from savegame_editor.containers.object_ids import ids_in
from savegame_editor.containers.object_versions import latest_fields, object_versions
from savegame_editor.containers.purchases import paid_pieces
from savegame_editor.containers.roster import (
    HERO_LABELS,
    PLAYER_CLASS,
    roster_ids,
)
from savegame_editor.foundation.text_cut import cut_last
from savegame_editor.inventory.amounts import current_amounts
from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.unreal_format.byte_reader import Reader
from savegame_editor.unreal_format.changed_map import (
    BY_PATH,
    ChangedMap,
    MapShape,
    followed_by,
    read_changed_map,
)
from savegame_editor.unreal_format.property_tags import Property, properties
from savegame_editor.wardrobe.clothes import Kind, Piece, read_clothes
from savegame_editor.wardrobe.collars import owned_gear
from savegame_editor.wardrobe.wanted_wardrobe import (
    GARMENTS,
    Garment,
    Look,
    WantedWardrobe,
    ready_to_wear,
)

type Outfit = Literal["Tactical", "Abbey", "Swimsuit"]
OUTFIT_CLASS = "/Script/CodaGame.GameState_CharacterOutfit"
OUTFITS_FIELD = "CharacterOutfits"
SLOTS_FIELD = "SlotMap"
TEMPLATE_FIELD = "PieceTemplate"
COLORS_FIELD = "PaletteMap"
BODY_FIELD = "MyTemplate"
PATH_BY_PATH = MapShape(key="ObjectProperty", value="ObjectProperty")
OUTFIT_NAMES: Mapping[str, Outfit] = {
    "CharacterOutfit_TacticalOutfit": "Tactical",
    "CharacterOutfit_AbbeyOutfit": "Abbey",
    "CharacterOutfit_SwimsuitOutfit": "Swimsuit",
}
MAIN_GARMENTS: Mapping[Outfit, Garment] = {
    "Tactical": "Suit",
    "Abbey": "Casual",
    "Swimsuit": "Swimwear",
}
HEADGEAR_GARMENTS: Mapping[Outfit, Garment] = {
    "Tactical": "Headgear",
    "Abbey": "Casual headgear",
}


@dataclass(frozen=True, slots=True)
class WornPiece:
    slot: AssetPath
    path: AssetPath
    colors: Mapping[AssetPath, AssetPath]


@dataclass(frozen=True, slots=True)
class WornOutfit:
    pieces: tuple[WornPiece, ...] = ()


@dataclass(frozen=True, slots=True)
class HeroOutfit:
    hero: HeroName
    outfit: Outfit
    object_id: ObjectId


def path_in(value: bytes) -> AssetPath:
    return AssetPath(Reader(value, 0).object_path())


def _short(path: str) -> str:
    return cut_last(path, ".").after


def _merged(
    history: bytes, class_names: tuple[str, ...], field: str
) -> Mapping[ObjectId, ChangedMap]:
    maps: dict[ObjectId, ChangedMap] = {}
    for version in object_versions(history, class_names):
        for found in version.fields:
            if found.name == field:
                earlier = maps.get(version.object_id, ChangedMap(shape=BY_PATH))
                later = read_changed_map(history, found, BY_PATH)
                maps[version.object_id] = followed_by(earlier, later)

    return maps


def hero_outfits(history: bytes) -> tuple[HeroOutfit, ...]:
    outfits = _merged(history, (HERO_CLASS, PLAYER_CLASS), OUTFITS_FIELD)

    return tuple(
        HeroOutfit(
            hero=hero,
            outfit=OUTFIT_NAMES[_short(path_in(key))],
            object_id=ids_in(value)[0].number,
        )
        for hero, number in roster_ids(history).items()
        if hero in HERO_LABELS and number in outfits
        for key, value in outfits[number].entries.items()
        if _short(path_in(key)) in OUTFIT_NAMES
    )


def _parts(value: bytes) -> Mapping[str, Property]:
    return {part.name: part for part in properties(value, 0, numbered=True)}


def worn_piece(slot: bytes, value: bytes) -> WornPiece:
    parts = _parts(value)
    template = Reader(value, parts[TEMPLATE_FIELD].value_offset)
    colors = read_changed_map(value, parts[COLORS_FIELD], PATH_BY_PATH)

    return WornPiece(
        slot=path_in(slot),
        path=AssetPath(template.object_path()),
        colors={
            path_in(category): path_in(color)
            for category, color in colors.entries.items()
        },
    )


def worn_outfits(history: bytes) -> Mapping[ObjectId, WornOutfit]:
    return {
        number: WornOutfit(
            pieces=tuple(
                worn_piece(slot, value) for slot, value in changed.entries.items()
            )
        )
        for number, changed in _merged(history, (OUTFIT_CLASS,), SLOTS_FIELD).items()
    }


def _body_of_the_hunter(history: bytes) -> str:
    for fields in latest_fields(history, PLAYER_CLASS).values():
        if BODY_FIELD in fields.values:
            return cut_last(path_in(fields.values[BODY_FIELD]), "_").after

    return ""


def _known_pieces(
    worn: WornOutfit, known: Mapping[AssetPath, Piece], kind: Kind
) -> list[Piece]:
    pieces = [known[found.path] for found in worn.pieces if found.path in known]

    return [piece for piece in pieces if piece.kind == kind]


def _headgear(worn: WornOutfit, known: Mapping[AssetPath, Piece]) -> Iterable[Piece]:
    on_the_head = _known_pieces(worn, known, "Headgear")
    yield from (piece for piece in on_the_head if not piece.is_nothing)
    yield from (piece for piece in known.values() if piece.is_bare_head)


def _suit_colors(worn: WornOutfit, known: Mapping[AssetPath, Piece]) -> Iterable[Piece]:
    for found in worn.pieces:
        if found.path in known and known[found.path].kind == "Suit":
            yield from (known[color] for color in found.colors.values())


def _worn_in(
    outfit: HeroOutfit, worn: WornOutfit, known: Mapping[AssetPath, Piece]
) -> Mapping[Garment, Piece]:
    main = MAIN_GARMENTS[outfit.outfit]
    found: dict[Garment, Piece] = {}
    for piece in _known_pieces(worn, known, GARMENTS[main]):
        found[main] = piece

    for color in _suit_colors(worn, known):
        found["Suit color"] = color

    if outfit.hero == PLAYER and outfit.outfit in HEADGEAR_GARMENTS:
        found[HEADGEAR_GARMENTS[outfit.outfit]] = next(iter(_headgear(worn, known)))

    return found


def _looks(
    history: bytes, outfits: tuple[HeroOutfit, ...], known: Mapping[AssetPath, Piece]
) -> Mapping[HeroName, Look]:
    worn = worn_outfits(history)
    looks: dict[HeroName, Look] = {}
    for outfit in outfits:
        if outfit.object_id in worn:
            earlier = looks.get(outfit.hero, Look(hero=outfit.hero, worn={}))
            found = _worn_in(outfit, worn[outfit.object_id], known)
            looks[outfit.hero] = replace(
                earlier,
                worn={
                    **earlier.worn,
                    **found,
                },
            )

    return {
        hero: look
        for hero, look in looks.items()
        if "Suit" in look.worn and "Suit color" in look.worn
    }


def _is_offered(piece: Piece, body: str, owned: frozenset[AssetPath]) -> bool:
    fits = not piece.body or piece.body == body

    return fits and (piece.source != "Story" or piece.path in owned)


def owned_wardrobe(history: bytes) -> WantedWardrobe:
    body = _body_of_the_hunter(history)
    amounts = current_amounts(history)
    stocked = frozenset(path for path, amount in amounts.items() if amount.value > 0)
    owned = stocked | owned_gear(history)
    offered = {
        piece.path: piece for piece in read_clothes() if _is_offered(piece, body, owned)
    }
    looks = _looks(history, hero_outfits(history), offered)
    known = {piece.hero for piece in offered.values() if piece.path in owned}
    heroes = known.union(looks)
    pieces = tuple(piece for piece in offered.values() if piece.hero in heroes)

    unlocked = [piece for piece in pieces if piece.path in owned]
    ready = ready_to_wear(unlocked, paid_pieces(history), looks)

    return WantedWardrobe(
        pieces=pieces,
        owned=ready,
        unpaid=frozenset(piece.path for piece in unlocked) - ready,
        recorded=looks,
        looks=looks,
    )
