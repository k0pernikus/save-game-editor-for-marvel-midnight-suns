from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Progress:
    regions: tuple[str, ...]
