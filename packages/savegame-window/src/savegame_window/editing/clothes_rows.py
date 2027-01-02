from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, replace

from savegame_editor.containers.kits import PLAYER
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
    source: str
    is_ticked: bool
    is_locked: bool
    is_owned: bool = False


@dataclass(frozen=True, slots=True)
class ClothesFilter:
    text: str = ""
    leaves_out_owned: bool = False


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


def _name(overview: Overview, piece: Piece) -> str:
    suits = [overview.suits[suit] for suit in piece.suits if suit in overview.suits]
    if not suits:
        return piece.title

    return f"{' / '.join(suits)}: {piece.title}"


def _row(overview: Overview, piece: Piece, title: str) -> ClothesRow:
    return ClothesRow(
        piece=piece,
        title=title,
        source=_source(overview, piece),
        is_ticked=piece.path in overview.unlocked,
        is_locked=piece.path in overview.wanted.owned or piece.path in overview.waiting,
        is_owned=piece.path in overview.wanted.owned,
    )


def _challenge_groups(overview: Overview) -> Iterable[ClothesGroup]:
    for task, title in CHALLENGES.items():
        rows = tuple(
            _row(
                overview, piece, f"{HERO_LABELS[piece.hero]}, {_name(overview, piece)}"
            )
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


def _rows_of(
    overview: Overview, pieces: Collection[Piece], part: str
) -> tuple[ClothesRow, ...]:
    places = {suit: place for place, suit in enumerate(overview.suits)}
    fitting = [piece for piece in pieces if _part_title(piece) == part]
    by_suit = sorted(
        fitting,
        key=lambda piece: min((places.get(s, -1) for s in piece.suits), default=0),
    )

    return tuple(_row(overview, piece, _name(overview, piece)) for piece in by_suit)


def _group(
    overview: Overview, title: str, pieces: Collection[Piece], parts: Iterable[str]
) -> ClothesGroup:
    filled = [
        ClothesGroup(
            title=part,
            rows=_rows_of(overview, pieces, part),
        )
        for part in parts
    ]

    return ClothesGroup(title=title, parts=tuple(part for part in filled if part.rows))


def _hero_groups(overview: Overview) -> Iterable[ClothesGroup]:
    for hero in HERO_LABELS:
        shown = [
            piece
            for piece in pieces_of(overview.wanted, hero)
            if piece.task not in CHALLENGES and not piece.is_nothing
        ]
        yield _group(
            overview,
            HERO_LABELS[hero],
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


def _is_wanted(row: ClothesRow, above: str, wanted: ClothesFilter) -> bool:
    if wanted.leaves_out_owned and row.is_owned:
        return False

    found_in = f"{above} {row.title}".casefold()
    words = wanted.text.casefold()

    return all(word in found_in for word in words.split())


def _filtered(group: ClothesGroup, above: str, wanted: ClothesFilter) -> ClothesGroup:
    titles = f"{above} {group.title}"
    parts = [_filtered(part, titles, wanted) for part in group.parts]

    return replace(
        group,
        rows=tuple(row for row in group.rows if _is_wanted(row, titles, wanted)),
        parts=tuple(part for part in parts if part.every_row),
    )


def filtered_groups(
    groups: Iterable[ClothesGroup], wanted: ClothesFilter
) -> tuple[ClothesGroup, ...]:
    filtered = [_filtered(group, "", wanted) for group in groups]

    return tuple(group for group in filtered if group.every_row)
