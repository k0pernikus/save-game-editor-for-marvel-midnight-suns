from dataclasses import dataclass

from savegame_editor.containers.kits import HeroName
from savegame_editor.wardrobe.clothes import Piece
from savegame_editor.wardrobe.wanted_wardrobe import (
    WantedWardrobe,
    needs_a_dlc,
    pieces_of,
)

WITH_A_DLC = "Comes with a DLC"
UNPAID = "Yours, but costs gloss"


@dataclass(frozen=True, slots=True)
class ClothesRow:
    piece: Piece
    kind: str
    source: str
    is_ticked: bool
    is_locked: bool


def _kind(wanted: WantedWardrobe, piece: Piece) -> str:
    if piece.task:
        return f"{piece.kind}, {piece.task}"

    if piece.kind == "Suit" and piece.source == "DLC":
        return "Suit, DLC"

    suits = [suit.title for suit in wanted.pieces if suit.path in piece.suits]
    if piece.kind != "Color" or not suits:
        return piece.kind

    return f"Color, {' / '.join(suits)}"


def _source(wanted: WantedWardrobe, piece: Piece) -> str:
    if piece.path in wanted.owned:
        return "Yours"

    if piece.how:
        return piece.how

    if needs_a_dlc(wanted, piece):
        return WITH_A_DLC

    if piece.path in wanted.unpaid:
        return UNPAID

    return piece.source


def offered_title(wanted: WantedWardrobe, piece: Piece) -> str:
    if piece.path in wanted.unlocked | wanted.unpaid:
        return piece.title

    if piece.how:
        return f"{piece.title} (not earned yet)"

    return f"{piece.title} (gets unlocked)"


def clothes_rows(wanted: WantedWardrobe, hero: HeroName) -> tuple[ClothesRow, ...]:
    return tuple(
        ClothesRow(
            piece=piece,
            kind=_kind(wanted, piece),
            source=_source(wanted, piece),
            is_ticked=piece.path in wanted.unlocked,
            is_locked=piece.path in wanted.owned or needs_a_dlc(wanted, piece),
        )
        for piece in pieces_of(wanted, hero)
        if not piece.is_nothing
    )
