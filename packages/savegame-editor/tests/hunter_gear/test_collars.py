import pytest

from savegame_editor.hunter_gear.collars import collar_bytes
from savegame_editor.inventory.asset_path import asset_in
from savegame_editor.unreal_format.byte_reader import Reader
from savegame_editor.unreal_format.property_tags import find_property

COLLARS = "/Game/Coda/Templates/Items/Gear/Hunter/Collar"


@pytest.mark.unit
def test_a_collar_made_from_the_example_keeps_nothing_of_its_kind() -> None:
    collar = asset_in(COLLARS, asset="Gear_HR_HNTR_Collar_Paragon")

    data = collar_bytes(collar)

    rarity = find_property(data, "Rarity", 0, numbered=True)
    assert b"Balanced" not in data
    assert data.count(b"Passive_HR_HNTR_ParagonCollar") > 0
    assert (
        Reader(data, rarity.value_offset)  # well-actually: multi-line
        .object_path()
        .endswith(".Rarity2")
    )
