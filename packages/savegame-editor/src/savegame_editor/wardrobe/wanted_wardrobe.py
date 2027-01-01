from collections.abc import Collection, Mapping
from dataclasses import dataclass, field, replace
from typing import Literal

from savegame_editor.containers.kits import HeroName
from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.wardrobe.clothes import Kind, Piece

type Garment = Literal[
    "Suit", "Suit color", "Headgear", "Casual", "Casual headgear", "Swimwear"
]
type Group = Literal["Everything", "Findable", "Earned", "Colors"]
GARMENTS: Mapping[Garment, Kind] = {
    "Suit": "Suit",
    "Suit color": "Color",
    "Headgear": "Headgear",
    "Casual": "Casual",
    "Casual headgear": "Headgear",
    "Swimwear": "Swimwear",
}


@dataclass(frozen=True, slots=True)
class Look:
    hero: HeroName
    worn: Mapping[Garment, Piece]


@dataclass(frozen=True, slots=True)
class ChangedGarment:
    hero: HeroName
    garment: Garment
    before: Piece
    after: Piece


@dataclass(frozen=True, slots=True)
class WantedWardrobe:
    pieces: tuple[Piece, ...] = ()
    owned: frozenset[AssetPath] = frozenset()
    added: frozenset[AssetPath] = frozenset()
    recorded: Mapping[HeroName, Look] = field(default_factory=dict)
    looks: Mapping[HeroName, Look] = field(default_factory=dict)
    pays_gloss: bool = True

    @property
    def unlocked(self) -> frozenset[AssetPath]:
        return self.owned | self.added

    @property
    def added_pieces(self) -> tuple[Piece, ...]:
        return tuple(piece for piece in self.pieces if piece.path in self.added)

    @property
    def changed_garments(self) -> tuple[ChangedGarment, ...]:
        return tuple(
            ChangedGarment(
                hero=hero,
                garment=garment,
                before=self.recorded[hero].worn[garment],
                after=piece,
            )
            for hero, look in self.looks.items()
            for garment, piece in look.worn.items()
            if self.recorded[hero].worn[garment] != piece
        )

    @property
    def change_count(self) -> int:
        return len(self.added) + len(self.changed_garments)


def pieces_of(wanted: WantedWardrobe, hero: HeroName) -> tuple[Piece, ...]:
    return tuple(piece for piece in wanted.pieces if piece.hero == hero)


def needs_a_dlc(wanted: WantedWardrobe, piece: Piece) -> bool:
    if piece.path in wanted.owned:
        return False

    missing = {
        other.path
        for other in wanted.pieces
        if other.source == "DLC" and other.path not in wanted.owned
    }
    fits_only_missing = bool(piece.suits) and missing.issuperset(piece.suits)

    return piece.path in missing or fits_only_missing


def _with_added(wanted: WantedWardrobe, paths: Collection[AssetPath]) -> WantedWardrobe:
    helmets = {
        helmet
        for piece in wanted.pieces
        if piece.path in paths
        for helmet in piece.helmets
    }

    return replace(wanted, added=(wanted.added | set(paths) | helmets) - wanted.owned)


def with_piece(wanted: WantedWardrobe, piece: Piece) -> WantedWardrobe:
    if needs_a_dlc(wanted, piece):
        return wanted

    return _with_added(
        wanted,
        [
            piece.path,
        ],
    )


def _is_wearable(wanted: WantedWardrobe, look: Look) -> bool:
    return all(piece.path in wanted.unlocked for piece in look.worn.values())


def without_piece(wanted: WantedWardrobe, piece: Piece) -> WantedWardrobe:
    dropped = frozenset((piece.path, *piece.helmets))
    left = replace(wanted, added=wanted.added - dropped)

    return replace(
        left,
        looks={
            hero: look if _is_wearable(left, look) else left.recorded[hero]
            for hero, look in left.looks.items()
        },
    )


def _is_in(wanted: WantedWardrobe, piece: Piece, group: Group) -> bool:
    match group:
        case "Everything":
            return True
        case "Colors":
            fits_a_suit = not wanted.unlocked.isdisjoint(piece.suits)

            return piece.kind == "Color" and fits_a_suit
        case _:
            return piece.source == group


def pieces_to_unlock(
    wanted: WantedWardrobe, heroes: Collection[HeroName], group: Group
) -> tuple[Piece, ...]:
    locked = [
        piece
        for piece in wanted.pieces
        if piece.hero in heroes and piece.path not in wanted.unlocked
    ]

    return tuple(
        piece
        for piece in locked
        if _is_in(wanted, piece, group) and not needs_a_dlc(wanted, piece)
    )


def with_unlocked(
    wanted: WantedWardrobe, heroes: Collection[HeroName], group: Group
) -> WantedWardrobe:
    pieces = pieces_to_unlock(wanted, heroes, group)

    return _with_added(wanted, [piece.path for piece in pieces])


def wearable(
    wanted: WantedWardrobe, hero: HeroName, garment: Garment
) -> tuple[Piece, ...]:
    suit = wanted.looks[hero].worn["Suit"].path
    unlocked = [
        piece
        for piece in pieces_of(wanted, hero)
        if piece.kind == GARMENTS[garment] and piece.path in wanted.unlocked
    ]
    bare = [piece for piece in unlocked if piece.is_bare_head]
    real = [piece for piece in unlocked if not piece.is_nothing]

    return (
        *bare,
        *(piece for piece in real if not piece.suits or suit in piece.suits),
    )


def _piece_at(wanted: WantedWardrobe, path: AssetPath) -> Piece:
    return next(piece for piece in wanted.pieces if piece.path == path)


def _headgear_with(wanted: WantedWardrobe, look: Look, suit: Piece) -> Piece:
    if suit.helmets:
        return _piece_at(wanted, suit.helmets[0])

    came_with_the_old_suit = look.worn["Headgear"].path in look.worn["Suit"].helmets
    if came_with_the_old_suit:
        return next(piece for piece in wanted.pieces if piece.is_bare_head)

    return look.worn["Headgear"]


def _in_suit(
    wanted: WantedWardrobe, look: Look, suit: Piece
) -> Mapping[Garment, Piece]:
    recorded = wanted.recorded[look.hero]
    if suit == recorded.worn["Suit"]:
        parts: tuple[Garment, ...] = ("Suit", "Suit color", "Headgear")

        return {part: recorded.worn[part] for part in parts if part in recorded.worn}

    brought: dict[Garment, Piece] = {
        "Suit": suit,
        "Suit color": _piece_at(wanted, suit.colors[0]),
    }
    if "Headgear" in look.worn:
        brought["Headgear"] = _headgear_with(wanted, look, suit)

    return brought


def with_worn(
    wanted: WantedWardrobe, hero: HeroName, garment: Garment, piece: Piece
) -> WantedWardrobe:
    look = wanted.looks[hero]
    changed: Mapping[Garment, Piece] = {
        garment: piece,
    }
    if garment == "Suit":
        changed = _in_suit(wanted, look, piece)

    return replace(
        wanted,
        looks={
            **wanted.looks,
            hero: Look(
                hero=hero,
                worn={
                    **look.worn,
                    **changed,
                },
            ),
        },
    )
