from itertools import groupby

import pytest

from savegame_editor.containers.kits import PLAYER
from savegame_editor.wardrobe.clothes import read_clothes
from savegame_editor.wardrobe.wanted_wardrobe import WantedWardrobe
from savegame_window.editing.clothes_rows import ClothesRow, clothes_rows


def _suits() -> list[ClothesRow]:
    pieces = tuple(piece for piece in read_clothes() if piece.source != "Story")
    rows = clothes_rows(WantedWardrobe(pieces=pieces), PLAYER)

    return [row for row in rows if row.piece.kind == "Suit"]


@pytest.mark.unit
def test_suits_of_one_kind_of_challenge_stand_together() -> None:
    groups = {
        kind: [row.piece.title for row in rows]
        for kind, rows in groupby(_suits(), key=lambda row: row.kind)
    }

    assert groups == {
        "Suit": [
            "Hunter",
        ],
        "Suit, Research": [
            "Borderline",
            "High Tech",
        ],
        "Suit, Balance": [
            "Dark",
            "Light",
        ],
        "Suit, Quest": [
            "Demonchylde",
            "Faithbreaker",
            "Super",
        ],
        "Suit, Collection": [
            "Ancestral",
            "Salem",
        ],
        "Suit, Legendary": [
            "Midnight Sun",
        ],
    }
