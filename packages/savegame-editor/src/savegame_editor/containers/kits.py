import base64
import json
from collections.abc import Mapping
from dataclasses import dataclass, replace
from importlib.resources import files
from typing import NewType

from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.inventory.object_table import InventoryError

ObjectId = NewType("ObjectId", int)
HeroName = NewType("HeroName", str)
PLAYER = HeroName("Character_HR_HNTR")
CARETAKER = HeroName("Character_HR_CRTK")

RARITY_WITHOUT_AN_EXAMPLE = {
    "Artifact_Mystic_Rarity2": 1,
    "Artifact_Mystic_Rarity3": 1,
    "Artifact_Tactics_Rarity2": 1,
    "Artifact_Tactics_Rarity3": 1,
    "EnemyLoot_Equipment_Hydra_Rarity3": 2,
}
MISSING_IN_THE_GAME = b"Reward_Character_Gear_Rarity3_Modded"
CLOSEST_IN_THE_GAME = b"Reward_Character_Gear_Rarity2_Modded"


@dataclass(frozen=True, slots=True)
class KitObject:
    class_name: str
    native_size: int
    object_id: ObjectId
    data: bytes


@dataclass(frozen=True, slots=True)
class Kit:
    objects: tuple[KitObject, ...]
    heroes: Mapping[ObjectId, HeroName]


def _kit_object(entry: object) -> KitObject:
    match entry:
        case {
            "class_name": str(class_name),
            "native_size": int(native_size),
            "object_id": int(object_id),
            "data": str(data),
        }:
            return KitObject(
                class_name=class_name,
                native_size=native_size,
                object_id=ObjectId(object_id),
                data=base64.b64decode(data),
            )
        case _:
            raise InventoryError("a container of the editor has a damaged object")


def read_kit(name: str, package: str = "savegame_editor.containers") -> Kit:
    source = files(package) / "examples" / f"{name}.json"
    match json.loads(source.read_text(encoding="utf-8")):
        case {"heroes": dict(heroes), "states": list(states)}:
            return Kit(
                objects=tuple(_kit_object(entry) for entry in states),
                heroes={
                    ObjectId(int(number)): HeroName(hero)
                    for number, hero in heroes.items()
                },
            )
        case _:
            raise InventoryError(f"the container {name} of the editor is damaged")


def example_card() -> KitObject:
    return read_kit("EnemyLoot_Equipment_Hydra_Rarity0").objects[1]


def _with_rarity(data: bytes, old: int, new: str) -> bytes:
    renamed = data.replace(f"Rarity{old}".encode(), new.encode())

    return renamed.replace(MISSING_IN_THE_GAME, CLOSEST_IN_THE_GAME)


def kit_of(container: AssetPath) -> Kit:
    name = container.rpartition(".")[-1]
    if name not in RARITY_WITHOUT_AN_EXAMPLE:
        return read_kit(name)

    old = RARITY_WITHOUT_AN_EXAMPLE[name]
    kind = name[: -len("Rarity0")]
    wanted = name[-len("Rarity0") :]
    example = read_kit(f"{kind}Rarity{old}")

    return replace(
        example,
        objects=tuple(
            replace(item, data=_with_rarity(item.data, old, wanted))
            for item in example.objects
        ),
    )
