from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TabPlace:
    row: int
    left: int


def tab_places(widths: Sequence[int], room: int, gap: int) -> list[TabPlace]:
    places: list[TabPlace] = []
    row = 0
    left = 0
    for width in widths:
        if left > 0 and left + width > room:
            row += 1
            left = 0

        places.append(TabPlace(row=row, left=left))
        left += width + gap

    return places
