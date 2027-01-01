import pytest
from small_history import END_OF_OBJECT, SmallObject, id_field, stored

from savegame_editor.containers.kits import ObjectId
from savegame_editor.containers.object_ids import id_property
from savegame_editor.room_upgrades.research_projects import (
    FINISHED_FIELD,
    MANAGER_CLASS,
    OPEN_FIELD,
    RESEARCH_CLASS,
    known_projects,
    with_finished_projects,
)
from savegame_editor.unreal_format.property_bytes import (
    object_property,
    objects_property,
    structs_property,
)

MANAGER = 5
FOLDER = "/Game/Coda/Templates/Recipes/Projects/Forge"
ARMORY, BLADE, ARM = (
    f"{FOLDER}/Recipe_Project_Research_{name}.Recipe_Project_Research_{name}"
    for name in ("HR_GHSR_01", "HR_GHSR_02", "HR_IRNM_02")
)


def _research(number: int, path: str) -> SmallObject:
    return SmallObject(
        RESEARCH_CLASS,
        -1,
        object_property("MyTemplate", path)
        + id_field("ObjectID", number)
        + END_OF_OBJECT,
    )


HISTORY = stored(
    [
        SmallObject(
            MANAGER_CLASS,
            -1,
            b"".join(
                [
                    structs_property(
                        OPEN_FIELD,
                        "StateObjectID",
                        [
                            id_property(ObjectId(6)),
                        ],
                    ),
                    objects_property(FINISHED_FIELD, (ARMORY,)),
                    id_field("ObjectID", MANAGER),
                    END_OF_OBJECT,
                ]
            ),
        ),
        _research(6, BLADE),
        _research(7, ARM),
    ]
)


def assert_states(history: bytes, expected: dict[str, str]) -> None:
    states = {
        project.research.gives: project.state for project in known_projects(history)
    }
    assert states == expected


@pytest.mark.integration
def test_open_running_and_finished_projects_are_told_apart() -> None:
    assert_states(
        HISTORY,
        {
            "Armory": "finished",
            "Legendary Blade": "open",
            "Articulated Arm": "running",
        },
    )


@pytest.mark.integration
def test_finishing_a_project_leaves_the_others_alone() -> None:
    name = "Recipe_Project_Research_HR_GHSR_02"

    after = with_finished_projects(HISTORY, frozenset((name,)))

    assert_states(
        after,
        {
            "Armory": "finished",
            "Legendary Blade": "finished",
            "Articulated Arm": "running",
        },
    )
