from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass

from savegame_editor.containers.kits import PLAYER, HeroName
from savegame_editor.containers.roster import HERO_LABELS
from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.wardrobe.clothes import Kind, Piece, Source, Task
from savegame_editor.wardrobe.wanted_wardrobe import (
    WantedWardrobe,
    pieces_of,
    waiting_for_a_dlc,
)

WITH_A_DLC = "Needs a DLC"
UNPAID = "Unlocked, but still costs gloss"
SOURCES: dict[Source, str] = {
    "Findable": "You can find it",
    "Earned": "You can earn it",
    "DLC": WITH_A_DLC,
    "Story": "Part of the story",
}
CHALLENGES: dict[Task, str] = {
    "Legendary": "Legendary challenges",
    "Balance": "Balance",
    "Quest": "Quests",
    "Research": "Research",
    "Collection": "Collections",
}
BASE_APPEARANCE = f"{HERO_LABELS[PLAYER]}, Base Appearance"
CLOTHES: dict[Kind, str] = {
    "Suit": "Suits",
    "Color": "Suit colors",
    "Casual": "Casual",
    "Swimwear": "Swimwear",
}
PROPS: dict[str, str] = {
    "_WholeHead": "Whole head props",
    "_WholeFace": "Whole face props",
    "_Head": "Head props",
    "_UpperFace": "Upper face props",
    "_LowerFace": "Lower face props",
}
PROP_COLORS = "Prop colors"
APPEARANCE: dict[Kind, str] = {
    "Face": "Faces",
    "Skin": "Skin",
    "Eyes": "Eyes",
    "Eyebrows": "Eyebrows",
    "Hair": "Hair",
    "Hair color": "Hair colors",
    "Facial hair": "Facial hair",
    "Eyeliner": "Eyeliner",
    "Eyeliner color": "Eyeliner colors",
    "Eyeshadow": "Eyeshadow",
    "Eyeshadow color": "Eyeshadow colors",
    "Lipstick": "Lipstick",
    "Lipstick color": "Lipstick colors",
    "Face sigil": "Face sigils",
    "Face sigil color": "Face sigil colors",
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


@dataclass(frozen=True, slots=True)
class Overview:
    wanted: WantedWardrobe
    unlocked: frozenset[AssetPath]
    waiting: frozenset[AssetPath]
    suits: Mapping[AssetPath, str]


def _overview(wanted: WantedWardrobe) -> Overview:
    return Overview(
        wanted=wanted,
        unlocked=wanted.unlocked,
        waiting=waiting_for_a_dlc(wanted),
        suits={
            piece.path: piece.title for piece in wanted.pieces if piece.kind == "Suit"
        },
    )


def _source(overview: Overview, piece: Piece) -> str:
    if piece.path in overview.wanted.owned:
        return "Unlocked"

    if piece.how:
        return piece.how

    if piece.path in overview.waiting:
        return WITH_A_DLC

    if piece.path in overview.wanted.unpaid:
        return UNPAID

    return SOURCES[piece.source]


def offered_title(wanted: WantedWardrobe, piece: Piece) -> str:
    if piece.path in wanted.unlocked | wanted.unpaid:
        return piece.title

    if piece.how:
        return f"{piece.title} (not earned yet)"

    return f"{piece.title} (will be unlocked)"


def _row(overview: Overview, piece: Piece, title: str) -> ClothesRow:
    suits = [overview.suits[suit] for suit in piece.suits if suit in overview.suits]

    return ClothesRow(
        piece=piece,
        title=title,
        worn_with=" / ".join(suits),
        source=_source(overview, piece),
        is_ticked=piece.path in overview.unlocked,
        is_locked=piece.path in overview.wanted.owned or piece.path in overview.waiting,
    )


def _challenge_groups(overview: Overview) -> Iterable[ClothesGroup]:
    for task, title in CHALLENGES.items():
        rows = tuple(
            _row(overview, piece, f"{HERO_LABELS[piece.hero]}, {piece.title}")
            for hero in HERO_LABELS
            for piece in pieces_of(overview.wanted, hero)
            if piece.task == task
        )
        if rows:
            yield ClothesGroup(title=title, rows=rows)


def _part_title(piece: Piece) -> str:
    match piece.kind:
        case "Headgear":
            return next(
                title for end, title in PROPS.items() if piece.slot.endswith(end)
            )
        case "Headgear color":
            return PROP_COLORS
        case kind:
            return (CLOTHES | APPEARANCE)[kind]


def _group(
    overview: Overview, title: str, pieces: Collection[Piece], parts: Iterable[str]
) -> ClothesGroup:
    filled = [
        ClothesGroup(
            title=part,
            rows=tuple(
                _row(overview, piece, piece.title)
                for piece in pieces
                if _part_title(piece) == part
            ),
        )
        for part in parts
    ]

    return ClothesGroup(title=title, parts=tuple(part for part in filled if part.rows))


def _hero_title(wanted: WantedWardrobe, hero: HeroName) -> str:
    if hero in wanted.looks:
        return HERO_LABELS[hero]

    return f"{HERO_LABELS[hero]} (not recruited yet)"


def _hero_groups(overview: Overview) -> Iterable[ClothesGroup]:
    for hero in HERO_LABELS:
        shown = [
            piece
            for piece in pieces_of(overview.wanted, hero)
            if piece.task not in CHALLENGES and not piece.is_nothing
        ]
        yield _group(
            overview,
            _hero_title(overview.wanted, hero),
            [piece for piece in shown if piece.kind not in APPEARANCE],
            (*CLOTHES.values(), *PROPS.values(), PROP_COLORS),
        )
        yield _group(
            overview,
            BASE_APPEARANCE,
            [piece for piece in shown if piece.kind in APPEARANCE],
            APPEARANCE.values(),
        )


def clothes_groups(wanted: WantedWardrobe) -> tuple[ClothesGroup, ...]:
    overview = _overview(wanted)

    return (
        *_challenge_groups(overview),
        *(group for group in _hero_groups(overview) if group.parts),
    )
