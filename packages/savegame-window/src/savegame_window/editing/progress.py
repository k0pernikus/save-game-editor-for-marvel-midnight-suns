from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Progress:
    heroes: tuple[str, ...]
    regions: tuple[str, ...]
