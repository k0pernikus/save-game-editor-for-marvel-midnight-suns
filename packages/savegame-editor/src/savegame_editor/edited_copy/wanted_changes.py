from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

from savegame_editor.resources.resource import ResourceName

ContainerContents = Literal["kept", "shuffled"]


@dataclass(frozen=True, slots=True)
class WantedChanges:
    amounts: Mapping[ResourceName, int]
    contents: ContainerContents

    @property
    def count(self) -> int:
        return len(self.amounts) + (1 if self.contents == "shuffled" else 0)
