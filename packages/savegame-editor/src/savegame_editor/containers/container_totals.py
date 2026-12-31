from collections import Counter
from collections.abc import Collection, Mapping
from random import SystemRandom

from savegame_editor.containers.added_containers import with_containers
from savegame_editor.containers.listed_objects import without_objects
from savegame_editor.containers.owned_containers import owned_containers
from savegame_editor.inventory.asset_path import AssetPath


def container_totals(history: bytes) -> Counter[AssetPath]:
    return Counter(owned.entry.template for owned in owned_containers(history))


def with_container_totals(history: bytes, wanted: Mapping[AssetPath, int]) -> bytes:
    if not wanted:
        return history

    owned = owned_containers(history)
    unwanted = [
        container
        for template, total in wanted.items()
        for container in [
            candidate for candidate in owned if candidate.entry.template == template
        ][total:]
    ]
    have = Counter(container.entry.template for container in owned)
    missing = {
        template: total - have[template]
        for template, total in wanted.items()
        if total > have[template]
    }

    return with_containers(without_objects(history, unwanted), missing, SystemRandom())


def with_shuffled_containers(
    history: bytes, kinds: Collection[AssetPath], wanted: Mapping[AssetPath, int]
) -> bytes:
    totals = {
        **container_totals(history),
        **wanted,
    }
    emptied = with_container_totals(history, dict.fromkeys(kinds, 0))

    return with_container_totals(emptied, {kind: totals.get(kind, 0) for kind in kinds})
