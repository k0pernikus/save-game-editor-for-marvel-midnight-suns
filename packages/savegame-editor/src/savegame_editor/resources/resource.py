from dataclasses import dataclass
from typing import Literal, NewType

from savegame_editor.inventory.asset_path import AssetPath

type CategoryTitle = Literal["Resources", "Reagents", "Gifts"]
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
    "Hero comics",
]
ResourceName = NewType("ResourceName", str)

COLLECTIBLES = "/Game/Coda/Environment/Strategy/Collectibles"


@dataclass(frozen=True, slots=True)
class Resource:
    name: ResourceName
    asset: AssetPath
    label: str
    plenty: int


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
