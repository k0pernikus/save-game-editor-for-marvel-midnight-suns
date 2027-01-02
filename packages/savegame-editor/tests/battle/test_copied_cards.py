import pytest

from savegame_editor.battle.copied_cards import NO_HERO_CARD, copied_card
from savegame_editor.containers.kits import ObjectId

HEROES = "/Game/Coda/Templates/Abilities/Heroes"
DRAIN_SOUL = f"{HEROES}/GhostRider/Ability_HR_GHSR_DrainSoul.Ability_HR_GHSR_DrainSoul"
BLESSING = (
    "/Game/Coda/Templates/Abilities/Mission/MissionCards/"
    "Ability_MissionCard_Blessing.Ability_MissionCard_Blessing"
)
NUMBER = ObjectId(1)


@pytest.mark.integration
@pytest.mark.parametrize(
    "level",
    [
        0,
        1,
    ],
)
def test_a_copy_made_in_a_battle_is_a_card_of_its_hero(level: int) -> None:
    copied = copied_card(NUMBER, DRAIN_SOUL, level=level)

    assert copied is not NO_HERO_CARD
    assert (copied.card.title, copied.card.hero, copied.is_upgraded) == (
        "Drain Soul",
        "Character_HR_GHSR",
        bool(level),
    )


@pytest.mark.integration
def test_a_mission_card_is_no_card_of_a_hero() -> None:
    assert copied_card(NUMBER, BLESSING, level=0) is NO_HERO_CARD
