from collections.abc import Mapping

from savegame_editor.containers.history_edits import Edit, applied
from savegame_editor.containers.kits import ObjectId
from savegame_editor.containers.object_fields import field_edits, newest_versions
from savegame_editor.containers.object_ids import id_property, ids_in
from savegame_editor.containers.object_versions import latest_fields
from savegame_editor.foundation.text_cut import cut_last
from savegame_editor.room_upgrades.research_catalogue import (
    Project,
    ProjectState,
    read_research,
)
from savegame_editor.unreal_format.byte_reader import Reader
from savegame_editor.unreal_format.property_bytes import (
    enum_property,
    flag_property,
    objects_property,
    structs_property,
)

MANAGER_CLASS = "/Script/CodaGame.GameState_ProjectManager"
RESEARCH_CLASS = "/Script/CodaGame.GameState_Research"
OPEN_FIELD = "AvailableProjects"
FINISHED_FIELD = "CompletedProjects"
REMOVED = "bRemoved"


def _finished_paths(fields: Mapping[str, bytes]) -> tuple[str, ...]:
    if FINISHED_FIELD not in fields:
        return ()

    reader = Reader(fields[FINISHED_FIELD], 0)

    return tuple(reader.object_path() for _ in range(reader.int32()))


def _asset_name(path: str) -> str:
    return cut_last(path, ".").after


def _templates(history: bytes) -> Mapping[ObjectId, str]:
    return {
        number: Reader(fields.values["MyTemplate"], 0).object_path()
        for number, fields in latest_fields(history, RESEARCH_CLASS).items()
        if REMOVED not in fields.values
    }


def _open_ids(fields: Mapping[str, bytes]) -> tuple[ObjectId, ...]:
    return tuple(found.number for found in ids_in(fields.get(OPEN_FIELD, b"")))


def known_projects(history: bytes) -> tuple[Project, ...]:
    states: dict[str, ProjectState] = {}
    templates = _templates(history)
    for fields in latest_fields(history, MANAGER_CLASS).values():
        is_open = set(_open_ids(fields.values))
        for number, path in templates.items():
            states[_asset_name(path)] = "open" if number in is_open else "running"

        for path in _finished_paths(fields.values):
            states[_asset_name(path)] = "finished"

    return tuple(
        Project(research=research, state=states[research.name])
        for research in read_research()
        if research.name in states
    )


def with_finished_projects(history: bytes, names: frozenset[str]) -> bytes:
    if not names:
        return history

    done = {
        number: path
        for number, path in _templates(history).items()
        if _asset_name(path) in names
    }
    versions = newest_versions(history, (MANAGER_CLASS, RESEARCH_CLASS))
    edits: list[Edit] = []
    for number, fields in latest_fields(history, MANAGER_CLASS).items():
        left = [
            id_property(entry)
            for entry in _open_ids(fields.values)
            if entry not in done
        ]
        finished = [
            *_finished_paths(fields.values),
            *done.values(),
        ]
        edits += field_edits(
            history,
            versions[number],
            {
                OPEN_FIELD: structs_property(OPEN_FIELD, "StateObjectID", left),
                FINISHED_FIELD: objects_property(FINISHED_FIELD, finished),
            },
        )

    for number in done:
        edits += field_edits(
            history,
            versions[number],
            {
                "JobStatus": enum_property("JobStatus", "EJobStatus", "Completed"),
                REMOVED: flag_property(REMOVED),
            },
        )

    return applied(history, edits)
