from datetime import UTC, datetime
from pathlib import Path

from savegame_editor.resources.catalogue import CONTAINERS, FINDABLE
from savegame_editor.resources.resource import ResourceName
from savegame_editor.save_folder.campaign_saves import CampaignSave, ListedSave


def _demo_save(title: str, *, hour: int) -> CampaignSave:
    return CampaignSave(
        path=Path(f"{title}.sav"),
        title=title,
        written_at=datetime(2026, 1, 1, hour, 30, tzinfo=UTC),
    )


OPENED = _demo_save("Day 24", hour=20)
DEMO_SAVES: list[ListedSave] = [
    OPENED,
    _demo_save("Day 24 - Return from Mission", hour=18),
    _demo_save("Mission 22", hour=17),
    _demo_save("Day 23", hour=15),
    _demo_save("Before the finale", hour=12),
]
UNFOUND = {
    "epic-blueprint",
    "legendary-blueprint",
    "mercury-totem",
    "nanotech-weave",
    "fury-totem",
}
RECORDED: dict[ResourceName, int] = {
    resource.name: max(resource.plenty // 7, number % 4)
    for number, resource in enumerate((*FINDABLE, *CONTAINERS.resources))
    if resource.name not in UNFOUND
}
CARRIED: dict[ResourceName, int] = {
    ResourceName("focusing-lens"): 1,
    ResourceName("healing-salve"): 1,
}
