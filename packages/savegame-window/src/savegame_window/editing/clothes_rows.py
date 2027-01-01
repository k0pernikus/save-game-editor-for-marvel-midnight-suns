from collections.abc import Iterable
from dataclasses import dataclass

from savegame_editor.containers.roster import HERO_LABELS
from savegame_editor.wardrobe.clothes import Kind, Piece, Task
from savegame_editor.wardrobe.wanted_wardrobe import (
    WantedWardrobe,
    needs_a_dlc,
    pieces_of,
)

WITH_A_DLC = "Comes with a DLC"
UNPAID = "Yours, but costs gloss"
CHALLENGES: dict[Task, str] = {
    "Legendary": "Legendary challenges",
    "Balance": "Balance",
    "Quest": "Quests",
    "Research": "Research",
    "Collection": "Collections",
}
PARTS: dict[Kind, str] = {
    "Suit": "Suits",
    "Color": "Suit colors",
    "Casual": "Casual",
    "Swimwear": "Swimwear",
    "Headgear": "Headgear",
    "Headgear color": "Headgear colors",
}


@dataclass(frozen=True, slots=True)
class ClothesRow:
    piece: Piece
    title: str
    worn_with: str
    source: str
    is_ticked: bool
    is_locked: bool


@dataclass(frozen=True, slots=True)
class ClothesGroup:
    title: str
    rows: tuple[ClothesRow, ...] = ()
    parts: tuple[ClothesGroup, ...] = ()

    @property
    def every_row(self) -> tuple[ClothesRow, ...]:
        inner = [row for part in self.parts for row in part.every_row]

        return (*self.rows, *inner)

    @property
    def ticked(self) -> int:
        return sum(row.is_ticked for row in self.every_row)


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


def _row(wanted: WantedWardrobe, piece: Piece, title: str) -> ClothesRow:
    suits = [suit.title for suit in wanted.pieces if suit.path in piece.suits]

    return ClothesRow(
        piece=piece,
        title=title,
        worn_with=" / ".join(suits),
        source=_source(wanted, piece),
        is_ticked=piece.path in wanted.unlocked,
        is_locked=piece.path in wanted.owned or needs_a_dlc(wanted, piece),
    )


def _challenge_groups(wanted: WantedWardrobe) -> Iterable[ClothesGroup]:
    for task, title in CHALLENGES.items():
        rows = tuple(
            _row(wanted, piece, f"{HERO_LABELS[piece.hero]}, {piece.title}")
            for hero in HERO_LABELS
            for piece in pieces_of(wanted, hero)
            if piece.task == task
        )
        if rows:
            yield ClothesGroup(title=title, rows=rows)


def _hero_groups(wanted: WantedWardrobe) -> Iterable[ClothesGroup]:
    for hero, label in HERO_LABELS.items():
        shown = [
            piece
            for piece in pieces_of(wanted, hero)
            if piece.task not in CHALLENGES and not piece.is_nothing
        ]
        parts = [
            ClothesGroup(
                title=title,
                rows=tuple(
                    _row(wanted, piece, piece.title)
                    for piece in shown
                    if piece.kind == kind
                ),
            )
            for kind, title in PARTS.items()
        ]
        if shown:
            yield ClothesGroup(
                title=label, parts=tuple(part for part in parts if part.rows)
            )


def clothes_groups(wanted: WantedWardrobe) -> tuple[ClothesGroup, ...]:
    return (*_challenge_groups(wanted), *_hero_groups(wanted))
