from savegame_editor.containers.kits import PLAYER, HeroName
from savegame_editor.wardrobe.clothes import Kind, Piece, read_clothes
from savegame_editor.wardrobe.wanted_wardrobe import (
    Garment,
    Look,
    WantedWardrobe,
    with_worn,
)
from savegame_picture.demo_heroes import HEROES

OWNED_EACH = 3
BLADE = HeroName("Character_HR_BLAD")
DEMON_HUNTER = "Demon Hunter"


def _is_shown(piece: Piece) -> bool:
    fits = piece.hero in HEROES and piece.body != "Male"

    return fits and piece.source != "Story"


PIECES = tuple(piece for piece in read_clothes() if _is_shown(piece))


def _first(hero: HeroName, kind: Kind) -> Piece:
    return next(
        piece
        for piece in PIECES
        if (piece.hero, piece.kind) == (hero, kind) and piece.source == "Earned"
    )


def _start(hero: HeroName) -> Look:
    suit = next(
        piece
        for piece in PIECES
        if piece.hero == hero and piece.path.endswith("_Suit01")
    )
    worn: dict[Garment, Piece] = {
        "Suit": suit,
        "Suit color": next(piece for piece in PIECES if piece.path in suit.colors),
        "Casual": _first(hero, "Casual"),
        "Swimwear": _first(hero, "Swimwear"),
    }
    if hero == PLAYER:
        bare = next(piece for piece in PIECES if piece.is_bare_head)
        worn |= {
            "Headgear": bare,
            "Casual headgear": bare,
        }

    return Look(hero=hero, worn=worn)


def _demo_wardrobe() -> WantedWardrobe:
    looks = {hero: _start(hero) for hero in HEROES}
    worn = {piece.path for look in looks.values() for piece in look.worn.values()}
    found = {piece.path for piece in PIECES[::OWNED_EACH] if piece.source != "DLC"}
    suit = next(piece for piece in PIECES if piece.title == DEMON_HUNTER)
    wardrobe = WantedWardrobe(
        pieces=PIECES,
        owned=frozenset((*worn, *found, suit.path)),
        recorded=looks,
        looks=looks,
    )
    dressed = with_worn(wardrobe, BLADE, "Suit", suit)

    return WantedWardrobe(
        pieces=dressed.pieces,
        owned=dressed.owned,
        recorded=dressed.looks,
        looks=dressed.looks,
    )


DEMO_WARDROBE = _demo_wardrobe()
