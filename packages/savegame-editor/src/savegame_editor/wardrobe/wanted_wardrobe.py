from collections.abc import Collection, Mapping
from dataclasses import dataclass, field, replace
from typing import Literal

from savegame_editor.containers.kits import HeroName
from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.wardrobe.clothes import Kind, Piece

type Garment = Literal[
    "Suit", "Suit color", "Headgear", "Casual", "Casual headgear", "Swimwear"
]
type Group = Literal["No challenges", "Everything", "Findable", "Earned", "Colors"]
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
    unpaid: frozenset[AssetPath] = frozenset()
    added: frozenset[AssetPath] = frozenset()
    recorded: Mapping[HeroName, Look] = field(default_factory=dict)
    looks: Mapping[HeroName, Look] = field(default_factory=dict)

    @property
    def gained(self) -> frozenset[AssetPath]:
        picked = [change.after for change in self.changed_garments]
        helmets = [helmet for piece in picked for helmet in piece.helmets]
        needed = {piece.path for piece in picked}.union(helmets)

        return (self.added | needed) - self.owned

    @property
    def unlocked(self) -> frozenset[AssetPath]:
        return self.owned | self.gained

    @property
    def gained_pieces(self) -> tuple[Piece, ...]:
        gained = self.gained

        return tuple(piece for piece in self.pieces if piece.path in gained)

    @property
    def received(self) -> frozenset[AssetPath]:
        new = [
            piece
            for piece in self.gained_pieces
            if piece.path not in self.unpaid and piece.kind != "Collar"
        ]
        weapons = {weapon.path for piece in new for weapon in piece.weapons}

        return frozenset(weapons).union(piece.path for piece in new)

    @property
    def new_collars(self) -> tuple[AssetPath, ...]:
        return tuple(
            piece.path for piece in self.gained_pieces if piece.kind == "Collar"
        )

    @property
    def heroes(self) -> frozenset[HeroName]:
        return frozenset(piece.hero for piece in self.pieces)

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
        return len(self.gained) + len(self.changed_garments)


def ready_to_wear(
    pieces: Collection[Piece],
    paid: Collection[AssetPath],
    looks: Mapping[HeroName, Look],
) -> frozenset[AssetPath]:
    worn = {piece.path for look in looks.values() for piece in look.worn.values()}
    settled = worn.union(paid)

    return frozenset(
        piece.path for piece in pieces if not piece.costs_gloss or piece.path in settled
    )


def pieces_of(wanted: WantedWardrobe, hero: HeroName) -> tuple[Piece, ...]:
    return tuple(piece for piece in wanted.pieces if piece.hero == hero)


def waiting_for_a_dlc(wanted: WantedWardrobe) -> frozenset[AssetPath]:
    in_the_save = wanted.owned | wanted.unpaid
    missing = frozenset(
        piece.path
        for piece in wanted.pieces
        if piece.source == "DLC" and piece.path not in in_the_save
    )
    only_for_missing = {
        piece.path
        for piece in wanted.pieces
        if piece.suits and missing.issuperset(piece.suits)
    }

    return missing.union(only_for_missing) - wanted.owned


def _with_added(wanted: WantedWardrobe, paths: Collection[AssetPath]) -> WantedWardrobe:
    helmets = {
        helmet
        for piece in wanted.pieces
        if piece.path in paths
        for helmet in piece.helmets
    }

    return replace(wanted, added=(wanted.added | set(paths) | helmets) - wanted.owned)


def with_pieces(wanted: WantedWardrobe, pieces: Collection[Piece]) -> WantedWardrobe:
    paths = {piece.path for piece in pieces}

    return _with_added(wanted, paths - waiting_for_a_dlc(wanted))


def without_pieces(wanted: WantedWardrobe, pieces: Collection[Piece]) -> WantedWardrobe:
    helmets = {helmet for piece in pieces for helmet in piece.helmets}
    dropped = helmets.union(piece.path for piece in pieces) - wanted.owned

    return replace(
        wanted,
        added=wanted.added - dropped,
        looks={
            hero: wanted.recorded[hero]
            if any(piece.path in dropped for piece in look.worn.values())
            else look
            for hero, look in wanted.looks.items()
        },
    )


def _is_in(piece: Piece, group: Group) -> bool:
    match group:
        case "Everything":
            return True
        case "No challenges":
            return not piece.task
        case "Colors":
            return piece.kind in {
                "Color",
                "Headgear color",
            }
        case _:
            return piece.source == group


def pieces_to_unlock(
    wanted: WantedWardrobe, heroes: Collection[HeroName], group: Group
) -> tuple[Piece, ...]:
    out_of_reach = wanted.unlocked | waiting_for_a_dlc(wanted)
    locked = [
        piece
        for piece in wanted.pieces
        if piece.hero in heroes and piece.path not in out_of_reach
    ]

    return tuple(piece for piece in locked if _is_in(piece, group))


def with_unlocked(
    wanted: WantedWardrobe, heroes: Collection[HeroName], group: Group
) -> WantedWardrobe:
    pieces = pieces_to_unlock(wanted, heroes, group)

    return _with_added(wanted, [piece.path for piece in pieces])


def _goes_with(piece: Piece, suit: Piece) -> bool:
    fits = not piece.suits or suit.path in piece.suits

    return fits or piece.path in suit.colors


def wearable(
    wanted: WantedWardrobe, hero: HeroName, garment: Garment
) -> tuple[Piece, ...]:
    look = wanted.looks[hero]
    suit = look.worn["Suit"]
    waiting = waiting_for_a_dlc(wanted)
    offered = [
        piece
        for piece in pieces_of(wanted, hero)
        if piece.kind == GARMENTS[garment] and piece.path not in waiting
    ]
    bare = [piece for piece in offered if piece.is_bare_head]
    real = [piece for piece in offered if not piece.is_nothing]

    return (
        *bare,
        *(piece for piece in real if _goes_with(piece, suit)),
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
