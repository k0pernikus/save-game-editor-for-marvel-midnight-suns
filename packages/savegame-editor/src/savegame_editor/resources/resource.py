from dataclasses import dataclass
from typing import Literal, NewType

from savegame_editor.inventory.asset_path import AssetPath

type CategoryTitle = Literal[
    "Resources", "Reagents", "Gifts", "Combat items", "Containers", "Paintings"
]
type SectionTitle = Literal[
    "Currencies",
    "Essences",
    "Blueprints",
    "Keys",
    "Mushrooms",
    "Plants",
    "Books",
    "Candles",
    "Comics",
    "Music boxes",
    "Snack boxes",
    "Abbey items",
    "DLC comics",
    "Common",
    "Rare",
    "Epic",
    "Legendary",
    "Gamma Coils",
    "Intel Caches",
    "Artifacts",
]
ResourceName = NewType("ResourceName", str)

MAX_AMOUNT = 2**31 - 1
COLLECTIBLES = "/Game/Coda/Environment/Strategy/Collectibles"


@dataclass(frozen=True, slots=True)
class Resource:
    name: ResourceName
    asset: AssetPath
    label: str
    plenty: int
    step: int = 10
    highest: int = MAX_AMOUNT


@dataclass(frozen=True, slots=True)
class Section:
    title: SectionTitle
    resources: tuple[Resource, ...]


@dataclass(frozen=True, slots=True)
class Category:
    title: CategoryTitle
    sections: tuple[Section, ...]
    must_be_found: bool

    @property
    def resources(self) -> tuple[Resource, ...]:
        return tuple(
            resource for section in self.sections for resource in section.resources
        )
