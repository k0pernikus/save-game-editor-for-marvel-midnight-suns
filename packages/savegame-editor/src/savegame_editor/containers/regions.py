from typing import NewType

from savegame_editor.containers.object_ids import ids_in
from savegame_editor.containers.object_versions import latest_fields
from savegame_editor.unreal_format.byte_reader import Reader

REGION_CLASS = "/Script/CodaGame.GameState_CodaRegion"
RegionName = NewType("RegionName", str)
NEW_YORK = RegionName("Region_NewYork")


def unlocked_regions(history: bytes) -> frozenset[RegionName]:
    regions = latest_fields(history, REGION_CLASS).values()
    unlocked = {
        RegionName(Reader(region.values["TemplateName_DEBUG"], 0).string())
        for region in regions
        if ids_in(region.values.get("Missions", b""))
    }

    return frozenset(
        unlocked
        | {
            NEW_YORK,
        }
    )
