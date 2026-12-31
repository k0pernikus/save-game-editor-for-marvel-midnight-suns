from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from random import Random

from savegame_editor.containers.added_objects import (
    ListedGroup,
    NewObject,
    owner_field,
    placement,
    with_field,
    with_listed_groups,
)
from savegame_editor.containers.kits import HeroName, Kit, ObjectId, kit_of
from savegame_editor.containers.loot import Operation
from savegame_editor.containers.object_ids import with_ids
from savegame_editor.containers.rolled_kits import rolled_kit
from savegame_editor.containers.roster import roster_ids
from savegame_editor.containers.stories import dealt_operations, story_progress
from savegame_editor.inventory.asset_path import AssetPath


@dataclass(frozen=True, slots=True)
class Destination:
    owner: ObjectId
    heroes: Mapping[HeroName, ObjectId]
    operations: Iterator[Operation]


def _new_container(
    template: AssetPath,
    kit: Kit,
    first_id: int,
    destination: Destination,
) -> ListedGroup:
    own_ids = {
        item.object_id: ObjectId(first_id + number)
        for number, item in enumerate(kit.objects)
    }
    hero_ids = {number: destination.heroes[hero] for number, hero in kit.heroes.items()}

    moved = [with_ids(item.data, own_ids | hero_ids) for item in kit.objects]
    owned = [
        with_field(
            moved[0], "OwnerID", owner_field(destination.owner), before="MyTemplate"
        ),
        *moved[1:],
    ]

    return ListedGroup(
        template=template,
        objects=tuple(
            NewObject(
                item=item,
                object_id=own_ids[item.object_id],
                data=data,
            )
            for item, data in zip(kit.objects, owned, strict=True)
        ),
    )


def _new_containers(
    wanted: Mapping[AssetPath, int],
    next_id: int,
    destination: Destination,
    chance: Random,
) -> Iterator[ListedGroup]:
    first_id = next_id
    for template, amount in wanted.items():
        for _ in range(amount):
            kit = rolled_kit(
                template, destination.heroes.keys(), destination.operations, chance
            )
            yield _new_container(template, kit, first_id, destination)
            first_id += len(kit.objects)


def _operation_count(wanted: Mapping[AssetPath, int]) -> int:
    operations = [
        amount
        for template, amount in wanted.items()
        for item in kit_of(template).objects
        if item.class_name.endswith("GameState_HeroOp")
    ]

    return sum(operations)


def with_containers(
    history: bytes, wanted: Mapping[AssetPath, int], chance: Random
) -> bytes:
    if not any(wanted.values()):
        return history

    place = placement(history)
    destination = Destination(
        owner=place.inventory_id,
        heroes=roster_ids(history),
        operations=iter(
            dealt_operations(
                story_progress(history),
                _operation_count(wanted),
                chance,
            )
        ),
    )
    added = list(_new_containers(wanted, place.next_id.number, destination, chance))

    return with_listed_groups(history, place, added)
