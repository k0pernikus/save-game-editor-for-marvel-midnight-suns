import pytest

from savegame_editor.containers.kits import PLAYER, HeroName
from savegame_editor.wardrobe.clothes import Piece, read_clothes
from savegame_editor.wardrobe.wanted_wardrobe import (
    Garment,
    Group,
    Look,
    WantedWardrobe,
    wearable,
    with_piece,
    with_unlocked,
    with_worn,
    without_piece,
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
def test_colors_alone_unlock_no_suit_and_skip_suits_still_to_be_earned() -> None:
    wanted = with_unlocked(
        _wardrobe(),
        [
            BLADE,
        ],
        "Colors",
    )

    suits = {suit for piece in wanted.added_pieces for suit in piece.suits}
    assert {piece.kind for piece in wanted.added_pieces} == {
        "Color",
    }
    assert suits == {
        _piece("TacticalOutfit_HR_BLAD_Suit01").path,
    }


@pytest.mark.unit
@pytest.mark.parametrize(
    "group",
    [
        "Findable",
        "Earned",
    ],
)
def test_a_button_unlocks_only_its_own_kind(group: Group) -> None:
    wanted = with_unlocked(_wardrobe(), HEROES, group)

    assert {piece.source for piece in wanted.added_pieces} == {
        group,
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

    assert "DLC" not in {piece.source for piece in wanted.added_pieces}
    assert _piece("HeroSkinPalette_HR_BLAD_DemonHunter_01") in wanted.added_pieces
    assert _piece("HeroSkinPalette_HR_BLAD_1602_01") not in wanted.added_pieces


@pytest.mark.unit
def test_a_suit_of_a_missing_dlc_cannot_be_ticked() -> None:
    before = _wardrobe()

    assert with_piece(before, _piece("TacticalOutfit_HR_BLAD_1602")) == before


@pytest.mark.unit
def test_one_hero_leaves_the_others_alone() -> None:
    wanted = with_unlocked(
        _wardrobe(),
        [
            CAPTAIN,
        ],
        "Everything",
    )

    assert {piece.hero for piece in wanted.added_pieces} == {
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
    dressed = with_worn(with_piece(_wardrobe(), suit), BLADE, "Suit", suit)

    assert without_piece(dressed, suit).change_count == 0


@pytest.mark.unit
def test_only_unlocked_clothes_can_be_worn() -> None:
    assert _titles(_wardrobe(), BLADE, "Suit") == {
        "Default",
    }
