import json
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from importlib.resources import files

from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.inventory.object_table import InventoryError
from savegame_editor.resources.resource import (
    Resource,
    ResourceName,
    Section,
    SectionTitle,
)

RARITIES: Mapping[str, SectionTitle] = {
    "Common": "Common",
    "Rare": "Rare",
    "Epic": "Epic",
    "Legendary": "Legendary",
}
MOST_COPIES = 99
SHORT_SIDE = 1024
LONG_SIDE = 1400


@dataclass(frozen=True, slots=True)
class Painting:
    resource: Resource
    artist: str
    year: str
    rarity: SectionTitle
    is_upright: bool

    @property
    def aspect(self) -> float:
        if self.is_upright:
            return SHORT_SIDE / LONG_SIDE

        return LONG_SIDE / SHORT_SIDE

    @property
    def name(self) -> ResourceName:
        return self.resource.name

    @property
    def title(self) -> str:
        return self.resource.label


def _painting(entry: object) -> Painting:
    match entry:
        case {
            "name": str(name),
            "path": str(path),
            "title": str(title),
            "artist": str(artist),
            "year": str(year),
            "rarity": str(rarity),
            "is_upright": bool(is_upright),
        }:
            return Painting(
                resource=Resource(
                    name=ResourceName(name),
                    asset=AssetPath(path),
                    label=title,
                    plenty=1,
                    step=1,
                    highest=MOST_COPIES,
                ),
                artist=artist,
                year=year,
                rarity=RARITIES[rarity],
                is_upright=is_upright,
            )
        case _:
            raise InventoryError("the list of paintings has a damaged entry")


@cache
def read_paintings() -> tuple[Painting, ...]:
    source = files("savegame_editor.resources") / "examples" / "paintings.json"
    match json.loads(source.read_text(encoding="utf-8")):
        case {"paintings": list(entries)}:
            return tuple(_painting(entry) for entry in entries)
        case _:
            raise InventoryError("the list of paintings is damaged")


PAINTING_SECTIONS = tuple(
    Section(
        title=rarity,
        resources=tuple(
            painting.resource
            for painting in read_paintings()
            if painting.rarity == rarity
        ),
    )
    for rarity in RARITIES.values()
)
