import pytest

from savegame_editor.containers.kits import PLAYER, HeroName
from savegame_editor.containers.roster import HERO_LABELS
from savegame_editor.wardrobe.clothes import read_clothes
from savegame_editor.wardrobe.wanted_wardrobe import WantedWardrobe
from savegame_window.editing.clothes_rows import ClothesGroup, clothes_groups

BLADE = HeroName("Character_HR_BLAD")


def _groups() -> dict[str, ClothesGroup]:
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
        group.title: group for group in clothes_groups(WantedWardrobe(pieces=pieces))
    }


@pytest.mark.unit
def test_challenge_suits_come_first_grouped_by_type() -> None:
    suits = {
        title: [row.title for row in group.rows]
        for title, group in _groups().items()
        if title not in HERO_LABELS.values()
    }

    assert suits == {
        "Legendary challenges": [
            "The Hunter, Midnight Sun",
            "Blade, Midnight Sun",
        ],
        "Balance": [
            "The Hunter, Dark",
            "The Hunter, Light",
        ],
        "Quests": [
            "The Hunter, Demonchylde",
            "The Hunter, Faithbreaker",
            "The Hunter, Super",
        ],
        "Research": [
            "The Hunter, Borderline",
            "The Hunter, High Tech",
        ],
        "Collections": [
            "The Hunter, Ancestral",
            "The Hunter, Salem",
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
