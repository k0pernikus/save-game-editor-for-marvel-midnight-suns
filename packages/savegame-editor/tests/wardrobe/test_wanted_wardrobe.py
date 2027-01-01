from collections import Counter
from dataclasses import replace

import pytest

from savegame_editor.containers.kits import PLAYER, HeroName
from savegame_editor.wardrobe.clothes import Piece, read_clothes
from savegame_editor.wardrobe.wanted_wardrobe import (
    Garment,
    Look,
    WantedWardrobe,
    ready_to_wear,
    wearable,
    with_pieces,
    with_unlocked,
    with_worn,
    without_pieces,
)

BLADE = HeroName("Character_HR_BLAD")
CAPTAIN = HeroName("Character_HR_CPTA")
HEROES = (PLAYER, BLADE, CAPTAIN)


def _piece(name: str) -> Piece:
    return next(piece for piece in read_clothes() if piece.path.endswith(f".{name}"))


def _wardrobe(*owned: str) -> WantedWardrobe:
    start = {
        "Suit": {
            PLAYER: "TacticalOutfit_HR_HNTR_Suit01",
            BLADE: "TacticalOutfit_HR_BLAD_Suit01",
            CAPTAIN: "TacticalOutfit_HR_CPTA_Suit01",
        },
        "Suit color": {
            PLAYER: "HeroSkinPalette_HR_HNTR_Default",
            BLADE: "HeroSkinPalette_HR_BLAD_BaseSuit_Default",
            CAPTAIN: "HeroSkinPalette_HR_CPTA_BaseSuit_Default",
        },
    }
    bare = _piece("TacticalOutfit_HR_HNTR_Prop_WholeHead_None")
    looks = {
        hero: Look(
            hero=hero,
            worn={
                "Suit": _piece(start["Suit"][hero]),
                "Suit color": _piece(start["Suit color"][hero]),
            },
        )
        for hero in HEROES
    }
    looks[PLAYER] = Look(
        hero=PLAYER,
        worn={
            **looks[PLAYER].worn,
            "Headgear": bare,
        },
    )
    worn = [piece for look in looks.values() for piece in look.worn.values()]

    return WantedWardrobe(
        pieces=tuple(
            piece
            for piece in read_clothes()
            if piece.hero in HEROES and piece.source != "Story"
        ),
        owned=frozenset(piece.path for piece in (*worn, *map(_piece, owned))),
        recorded=looks,
        looks=looks,
    )


def _titles(wanted: WantedWardrobe, hero: HeroName, garment: Garment) -> set[str]:
    return {piece.title for piece in wearable(wanted, hero, garment)}


def assert_wears(wanted: WantedWardrobe, hero: HeroName, **expected: str) -> None:
    worn = wanted.looks[hero].worn
    actual = {
        "suit": worn["Suit"].title,
        "color": worn["Suit color"].title,
    }
    if "Headgear" in worn:
        actual["headgear"] = worn["Headgear"].title

    assert actual == expected


@pytest.mark.unit
def test_colors_alone_unlock_no_suit() -> None:
    wanted = with_unlocked(
        _wardrobe(),
        [
            BLADE,
        ],
        "Colors",
    )

    assert {piece.kind for piece in wanted.gained_pieces} == {
        "Color",
    }
    assert _piece("HeroSkinPalette_HR_BLAD_MidnightSun_01") in wanted.gained_pieces


@pytest.mark.unit
def test_only_suits_with_a_task_stay_to_be_earned() -> None:
    wanted = with_unlocked(_wardrobe(), HEROES, "No challenges")

    locked = [piece for piece in wanted.pieces if piece.path not in wanted.unlocked]
    midnight_sun = _piece("TacticalOutfit_HR_BLAD_MidnightSun")
    assert midnight_sun in locked
    assert [piece for piece in locked if not piece.how and piece.source != "DLC"] == [
        piece for piece in locked if piece.suits and not piece.how
    ]


@pytest.mark.unit
def test_the_helmet_of_a_challenge_suit_stays_locked_with_it() -> None:
    wanted = with_unlocked(_wardrobe(), HEROES, "No challenges")

    rewards = [piece for piece in wanted.pieces if piece.task and piece.helmets]
    helmets = {helmet for suit in rewards for helmet in suit.helmets}
    assert helmets
    assert helmets.isdisjoint(wanted.unlocked)


@pytest.mark.unit
def test_items_from_chests_are_not_earned() -> None:
    wanted = with_unlocked(_wardrobe(), HEROES, "Earned")

    assert {piece.source for piece in wanted.gained_pieces} == {
        "Earned",
    }


@pytest.mark.unit
def test_everything_leaves_out_a_dlc_the_save_does_not_have() -> None:
    wanted = with_unlocked(
        _wardrobe("TacticalOutfit_HR_BLAD_DemonHunter"),
        [
            BLADE,
        ],
        "Everything",
    )

    assert "DLC" not in {piece.source for piece in wanted.gained_pieces}
    assert _piece("HeroSkinPalette_HR_BLAD_DemonHunter_01") in wanted.gained_pieces
    assert _piece("HeroSkinPalette_HR_BLAD_1602_01") not in wanted.gained_pieces


@pytest.mark.unit
def test_a_suit_of_a_missing_dlc_cannot_be_ticked() -> None:
    before = _wardrobe()

    assert (
        with_pieces(
            before,
            [
                _piece("TacticalOutfit_HR_BLAD_1602"),
            ],
        )
        == before
    )


@pytest.mark.unit
def test_one_hero_leaves_the_others_alone() -> None:
    wanted = with_unlocked(
        _wardrobe(),
        [
            CAPTAIN,
        ],
        "Everything",
    )

    assert {piece.hero for piece in wanted.gained_pieces} == {
        CAPTAIN,
    }


@pytest.mark.unit
def test_only_colors_of_the_worn_suit_are_offered() -> None:
    unlocked = with_unlocked(
        _wardrobe(),
        [
            CAPTAIN,
        ],
        "Everything",
    )
    suit = _piece("TacticalOutfit_HR_CPTA_MidnightSun")

    dressed = with_worn(unlocked, CAPTAIN, "Suit", suit)

    offered = wearable(dressed, CAPTAIN, "Suit color")
    assert all(suit.path in color.suits for color in offered)
    assert_wears(dressed, CAPTAIN, suit="Midnight Sun", color="Default")
    assert dressed.looks[CAPTAIN].worn["Suit color"] in offered


@pytest.mark.unit
def test_a_suit_brings_its_helmet_and_takes_it_along_again() -> None:
    unlocked = with_unlocked(
        _wardrobe(),
        [
            PLAYER,
        ],
        "Everything",
    )
    dark = _piece("TacticalOutfit_HR_HNTR_Dark")
    light = _piece("TacticalOutfit_HR_HNTR_Light")

    in_the_dark = with_worn(unlocked, PLAYER, "Suit", dark)
    in_the_light = with_worn(in_the_dark, PLAYER, "Suit", light)

    assert_wears(
        in_the_dark, PLAYER, suit="Dark", color="Default", headgear="Dark Helm"
    )
    assert_wears(in_the_light, PLAYER, suit="Light", color="Default", headgear="None")


@pytest.mark.unit
def test_going_back_to_the_old_suit_is_no_change() -> None:
    unlocked = with_unlocked(
        _wardrobe(),
        [
            BLADE,
        ],
        "Earned",
    )
    suit = _piece("TacticalOutfit_HR_BLAD_MidnightSun")
    changed = with_worn(unlocked, BLADE, "Suit", suit)

    back = with_worn(changed, BLADE, "Suit", _piece("TacticalOutfit_HR_BLAD_Suit01"))

    assert back.changed_garments == ()


@pytest.mark.unit
def test_an_unticked_suit_is_taken_off() -> None:
    suit = _piece("TacticalOutfit_HR_BLAD_MidnightSun")
    dressed = with_worn(
        with_pieces(
            _wardrobe(),
            [
                suit,
            ],
        ),
        BLADE,
        "Suit",
        suit,
    )

    assert (
        without_pieces(
            dressed,
            [
                suit,
            ],
        ).change_count
        == 0
    )


@pytest.mark.unit
def test_wearing_a_locked_suit_unlocks_it_only_while_it_is_worn() -> None:
    before = _wardrobe()
    suit = _piece("TacticalOutfit_HR_BLAD_MidnightSun")

    dressed = with_worn(before, BLADE, "Suit", suit)
    back = with_worn(dressed, BLADE, "Suit", _piece("TacticalOutfit_HR_BLAD_Suit01"))

    assert dressed.gained_pieces == (suit,)
    assert back.change_count == 0


@pytest.mark.unit
def test_a_suit_of_a_missing_dlc_is_not_offered() -> None:
    assert "Blade 1602" not in _titles(_wardrobe(), BLADE, "Suit")


@pytest.mark.unit
def test_clothes_that_still_cost_gloss_are_not_ready_unless_worn() -> None:
    worn = _piece("AbbeyOutfit_HR_BLAD_Set1")
    paid = _piece("AbbeyOutfit_HR_BLAD_Set5")
    unpaid = _piece("AbbeyOutfit_HR_BLAD_BookClub")
    free = _piece("TacticalOutfit_HR_BLAD_DemonHunter")
    looks = {
        BLADE: Look(
            hero=BLADE,
            worn={
                "Casual": worn,
            },
        ),
    }

    ready = ready_to_wear(
        [
            worn,
            paid,
            unpaid,
            free,
        ],
        [
            paid.path,
        ],
        looks,
    )

    assert ready == {
        worn.path,
        paid.path,
        free.path,
    }


@pytest.mark.unit
def test_a_dlc_suit_that_only_costs_gloss_is_unlocked_with_its_colors() -> None:
    suit = _piece("TacticalOutfit_HR_BLAD_1602")
    before = replace(
        _wardrobe(),
        unpaid=frozenset(
            [
                suit.path,
            ]
        ),
    )

    wanted = with_unlocked(
        before,
        [
            BLADE,
        ],
        "No challenges",
    )

    assert suit in wanted.gained_pieces
    assert _piece("HeroSkinPalette_HR_BLAD_1602_01") in wanted.gained_pieces


@pytest.mark.unit
def test_the_missing_helmet_of_a_suit_worn_from_the_start_is_no_change() -> None:
    start = _wardrobe()
    dark = _piece("TacticalOutfit_HR_HNTR_Dark")
    look = Look(
        hero=PLAYER,
        worn={
            **start.looks[PLAYER].worn,
            "Suit": dark,
        },
    )
    looks = {
        **start.looks,
        PLAYER: look,
    }

    opened = replace(
        start,
        owned=start.owned
        | {
            dark.path,
        },
        recorded=looks,
        looks=looks,
    )

    assert opened.change_count == 0


@pytest.mark.unit
def test_every_suit_offers_the_color_it_starts_with() -> None:
    suits = [piece for piece in read_clothes() if piece.kind == "Suit"]
    pieces = {piece.path: piece for piece in read_clothes()}
    missing = []
    for suit in suits:
        color = pieces[suit.colors[0]]
        looks = {
            suit.hero: Look(
                hero=suit.hero,
                worn={
                    "Suit": suit,
                    "Suit color": color,
                },
            ),
        }
        wanted = WantedWardrobe(
            pieces=(suit, color),
            owned=frozenset(pieces),
            recorded=looks,
            looks=looks,
        )
        if color not in wearable(wanted, suit.hero, "Suit color"):
            missing.append(suit.path)

    assert missing == []


@pytest.mark.unit
def test_an_unlocked_suit_comes_with_its_weapons() -> None:
    suit = _piece("TacticalOutfit_HR_HNTR_MidnightSun")
    wanted = with_pieces(
        _wardrobe(),
        [
            suit,
        ],
    )

    weapons = {weapon.path for weapon in suit.weapons}
    assert weapons
    assert weapons <= wanted.received
    assert weapons.isdisjoint(wanted.gained)


@pytest.mark.unit
def test_no_hero_is_offered_the_same_outfit_twice() -> None:
    outfits = Counter(
        (piece.hero, piece.kind, piece.title)
        for piece in read_clothes()
        if piece.kind
        in {
            "Suit",
            "Casual",
        }
        and piece.source != "Story"
    )

    assert [outfit for outfit, count in outfits.items() if count > 1] == []
