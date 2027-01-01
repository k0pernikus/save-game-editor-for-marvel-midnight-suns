from collections.abc import Iterable, Mapping

from savegame_editor.containers.history_edits import Edit, applied
from savegame_editor.containers.kits import ObjectId
from savegame_editor.containers.object_fields import field_edits, newest_versions
from savegame_editor.containers.object_ids import id_property
from savegame_editor.containers.object_versions import ObjectVersion
from savegame_editor.containers.purchases import paid_pieces, with_paid_pieces
from savegame_editor.inventory.amounts import with_amounts
from savegame_editor.inventory.asset_path import AssetPath, asset_in
from savegame_editor.unreal_format.byte_reader import path_bytes
from savegame_editor.unreal_format.changed_map import (
    BY_PATH,
    END_OF_STRUCT,
    ChangedMap,
    changed_map_in,
    map_bytes,
    with_entries,
)
from savegame_editor.unreal_format.property_bytes import (
    float_property,
    object_property,
    struct_property,
)
from savegame_editor.wardrobe.clothes import Piece
from savegame_editor.wardrobe.wanted_wardrobe import (
    ChangedGarment,
    Garment,
    Look,
    WantedWardrobe,
)
from savegame_editor.wardrobe.worn_clothes import (
    COLORS_FIELD,
    OUTFIT_CLASS,
    PATH_BY_PATH,
    SLOTS_FIELD,
    TEMPLATE_FIELD,
    Outfit,
    WornOutfit,
    WornPiece,
    hero_outfits,
    worn_outfits,
)

REMEMBERED_FIELD = "MostRecentlyAssignedMap"
NOT_AN_OBJECT = ObjectId(0)
PALETTES = "/Game/Coda/Templates/Items/Resources/Palettes"
SUIT_COLOR = asset_in(f"{PALETTES}/Categories", asset="HeroSkinPaletteCategory_HR")
HEAD_COLOR = asset_in(
    f"{PALETTES}/Hunter/WholeHeadProps", asset="Palette_HR_HNTR_Prop_WholeHead_Default"
)
WHOLE_FACE = "_WholeFace"
OUTFITS: Mapping[Garment, Outfit] = {
    "Suit": "Tactical",
    "Suit color": "Tactical",
    "Headgear": "Tactical",
    "Casual": "Abbey",
    "Casual headgear": "Abbey",
    "Swimwear": "Swimsuit",
}


def _colors_bytes(colors: Mapping[AssetPath, AssetPath]) -> bytes:
    entries = {
        path_bytes(category): path_bytes(color) for category, color in colors.items()
    }

    return map_bytes(COLORS_FIELD, ChangedMap(shape=PATH_BY_PATH, entries=entries))


def worn_bytes(piece: WornPiece) -> bytes:
    return b"".join(
        [
            struct_property("PieceID", "StateObjectID", id_property(NOT_AN_OBJECT)),
            object_property(TEMPLATE_FIELD, piece.path),
            _colors_bytes(piece.colors),
            float_property("Opacity", 1.0),
            END_OF_STRUCT,
        ]
    )


def _suit_slots(look: Look) -> Iterable[WornPiece]:
    suit = look.worn["Suit"]
    color = {
        SUIT_COLOR: look.worn["Suit color"].path,
    }
    yield WornPiece(slot=suit.slot, path=suit.path, colors=color)
    for weapon in suit.weapons:
        yield WornPiece(
            slot=weapon.slot,
            path=weapon.path,
            colors={
                category: path for category, path in color.items() if weapon.is_colored
            },
        )


def _clothes_slot(piece: Piece) -> WornPiece:
    colors = dict(zip((SUIT_COLOR,), piece.colors, strict=False))

    return WornPiece(slot=piece.slot, path=piece.path, colors=colors)


def _head_colors(slot: AssetPath) -> Mapping[AssetPath, AssetPath]:
    part = "FullMask" if slot.endswith(WHOLE_FACE) else "WholeHead"

    return {
        asset_in(
            f"{PALETTES}/Categories",
            asset=f"PaletteCategory_Tactical_Props_{part}_Color{number}",
        ): HEAD_COLOR
        for number in (1, 2)
    }


def _colors_on_the_head(
    slot: AssetPath, worn: WornOutfit
) -> Mapping[AssetPath, AssetPath]:
    for found in worn.pieces:
        if found.slot == slot:
            return found.colors

    return _head_colors(slot)


def _head_slots(
    wanted: WantedWardrobe, picked: Piece, worn: WornOutfit
) -> Iterable[WornPiece]:
    for nothing in wanted.pieces:
        if nothing.is_nothing:
            piece = picked if picked.slot == nothing.slot else nothing
            yield WornPiece(
                slot=piece.slot,
                path=piece.path,
                colors=_colors_on_the_head(piece.slot, worn),
            )


def _new_slots(
    wanted: WantedWardrobe, change: ChangedGarment, worn: WornOutfit
) -> Iterable[WornPiece]:
    match change.garment:
        case "Suit" | "Suit color":
            return _suit_slots(wanted.looks[change.hero])
        case "Headgear" | "Casual headgear":
            return _head_slots(wanted, change.after, worn)
        case "Casual" | "Swimwear":
            return [
                _clothes_slot(change.after),
            ]


def _remembered(look: Look) -> Mapping[bytes, bytes]:
    colors = {
        SUIT_COLOR: look.worn["Suit color"].path,
    }

    return {
        path_bytes(look.worn["Suit"].path): _colors_bytes(colors) + END_OF_STRUCT,
    }


def _is_about_the_suit(change: ChangedGarment) -> bool:
    return change.garment in {
        "Suit",
        "Suit color",
    }


def _outfit_fields(
    history: bytes,
    version: ObjectVersion,
    wanted: WantedWardrobe,
    changes: list[ChangedGarment],
) -> Mapping[str, bytes]:
    worn = worn_outfits(history)[version.object_id]
    slots = {
        path_bytes(piece.slot): worn_bytes(piece)
        for change in changes
        for piece in _new_slots(wanted, change, worn)
    }
    current = changed_map_in(history, version.fields, SLOTS_FIELD, BY_PATH)
    fields = {
        SLOTS_FIELD: map_bytes(SLOTS_FIELD, with_entries(current, slots)),
    }
    for change in changes:
        if _is_about_the_suit(change):
            earlier = changed_map_in(history, version.fields, REMEMBERED_FIELD, BY_PATH)
            remembered = with_entries(earlier, _remembered(wanted.looks[change.hero]))
            fields[REMEMBERED_FIELD] = map_bytes(REMEMBERED_FIELD, remembered)

    return fields


def _dressed(history: bytes, wanted: WantedWardrobe) -> bytes:
    versions = newest_versions(history, (OUTFIT_CLASS,))
    edits: list[Edit] = []
    for outfit in hero_outfits(history):
        changes = [
            change
            for change in wanted.changed_garments
            if change.hero == outfit.hero and OUTFITS[change.garment] == outfit.outfit
        ]
        if changes:
            version = versions[outfit.object_id]
            fields = _outfit_fields(history, version, wanted, changes)
            edits += field_edits(history, version, fields)

    return applied(history, edits)


def _to_pay(history: bytes, wanted: WantedWardrobe) -> list[AssetPath]:
    worn = [change.after for change in wanted.changed_garments]
    added = [piece for piece in wanted.added_pieces if wanted.pays_gloss]
    paid = set(paid_pieces(history))

    return [
        path
        for path in dict.fromkeys(
            piece.path for piece in (*added, *worn) if piece.costs_gloss
        )
        if path not in paid
    ]


def with_wardrobe(history: bytes, wanted: WantedWardrobe) -> bytes:
    if wanted.change_count == 0:
        return history

    unlocked = with_amounts(history, dict.fromkeys(wanted.added, 1))
    paid = with_paid_pieces(unlocked, _to_pay(unlocked, wanted))

    return _dressed(paid, wanted)
