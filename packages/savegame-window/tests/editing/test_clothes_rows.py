import pytest

from savegame_editor.containers.kits import PLAYER, HeroName
from savegame_editor.containers.roster import HERO_LABELS
from savegame_editor.wardrobe.clothes import read_clothes
from savegame_editor.wardrobe.wanted_wardrobe import Look, WantedWardrobe
from savegame_window.editing.clothes_rows import (
    BASE_APPEARANCE,
    ClothesGroup,
    clothes_groups,
)

BLADE = HeroName("Character_HR_BLAD")


def _groups() -> dict[str, ClothesGroup]:
    looks = {hero: Look(hero=hero, worn={}) for hero in (PLAYER, BLADE)}
    pieces = tuple(
        piece
        for piece in read_clothes()
        if piece.hero
        in {
            PLAYER,
            BLADE,
        }
        and piece.source != "Story"
    )

    return {
        group.title: group
        for group in clothes_groups(WantedWardrobe(pieces=pieces, looks=looks))
    }


@pytest.mark.unit
def test_challenge_suits_come_first_grouped_by_type() -> None:
    suits = {
        title: [row.title for row in group.rows]
        for title, group in _groups().items()
        if title
        not in {
            *HERO_LABELS.values(),
            BASE_APPEARANCE,
        }
    }

    assert suits == {
        "Legendary challenges": [
            "The Hunter, Midnight Sun",
            "The Hunter, Midnight Sun Hood",
            "Blade, Midnight Sun",
        ],
        "Balance": [
            "The Hunter, Dark",
            "The Hunter, Light",
            "The Hunter, Dark Helm",
        ],
        "Quests": [
            "The Hunter, Demonchylde",
            "The Hunter, Faithbreaker",
            "The Hunter, Super",
            "The Hunter, Faithbreaker Helm",
            "The Hunter, Balanced Collar",
            "The Hunter, Ivory Collar",
            "The Hunter, Obsidian Collar",
            "The Hunter, Paragon Collar",
            "The Hunter, Renegade Collar",
            "The Hunter, Unity Collar",
        ],
        "Research": [
            "The Hunter, Borderline",
            "The Hunter, High Tech",
        ],
        "Collections": [
            "The Hunter, Ancestral",
            "The Hunter, Salem",
            "The Hunter, Ancestral Helm",
        ],
    }


@pytest.mark.unit
def test_every_piece_is_listed_once() -> None:
    listed = [row.piece.path for group in _groups().values() for row in group.every_row]

    assert len(listed) == len(set(listed))
    assert [part.title for part in _groups()["Blade"].parts] == [
        "Suits",
        "Suit colors",
        "Casual",
        "Swimwear",
    ]


@pytest.mark.unit
def test_whole_face_props_and_sigils_are_listed_in_full() -> None:
    groups = _groups()
    props = {part.title: len(part.rows) for part in groups["The Hunter"].parts}
    looks = {part.title: len(part.rows) for part in groups[BASE_APPEARANCE].parts}

    assert (props["Whole face props"], looks["Face sigils"]) == (17, 23)
