from collections.abc import Collection, Sequence
from dataclasses import dataclass
from itertools import cycle, islice, zip_longest
from random import Random

from savegame_editor.containers.kits import HeroName, ObjectId
from savegame_editor.containers.loot import Operation, read_loot
from savegame_editor.containers.object_ids import ids_in
from savegame_editor.containers.object_versions import LatestFields, latest_fields
from savegame_editor.containers.owned_containers import owned_containers
from savegame_editor.containers.regions import RegionName, unlocked_regions
from savegame_editor.containers.roster import known_heroes, roster_ids
from savegame_editor.unreal_format.byte_reader import stored_name

CLASSES = "/Script/CodaGame.GameState"
WAITING_LISTS = (
    "AvailableProjects",
    "InProgressProjects",
    "PendingCompletionProjects",
)


@dataclass(frozen=True, slots=True)
class StoryProgress:
    completed: Collection[str]
    waiting: Collection[str]
    quests: Collection[str]
    roster: Collection[HeroName]
    known_heroes: Collection[HeroName]
    regions: Collection[RegionName]


def is_offered(operation: Operation, progress: StoryProgress) -> bool:
    used = {
        *progress.completed,
        *progress.waiting,
    }
    if operation.name in used and not operation.repeats:
        return False

    requirements = (
        operation.after <= set(progress.completed),
        operation.quests <= set(progress.quests),
        operation.heroes | operation.met <= set(progress.roster),
        operation.dlc_heroes <= set(progress.known_heroes),
        operation.region in progress.regions,
    )

    return all(requirements)


def _with_different_pairs(
    operations: Sequence[Operation], chance: Random
) -> list[Operation]:
    places = {
        name: chance.random()
        for name in sorted({operation.name for operation in operations})
    }
    grouped = sorted(operations, key=lambda operation: places[operation.name])
    half = (len(grouped) + 1) // 2
    pairs = list(zip_longest(grouped[:half], grouped[half:]))
    chance.shuffle(pairs)

    return [operation for pair in pairs for operation in pair if operation]


def dealt_operations(
    progress: StoryProgress, count: int, chance: Random
) -> list[Operation]:
    offered = [
        operation
        for operation in read_loot().operations
        if is_offered(operation, progress)
    ]
    stories = [operation for operation in offered if not operation.repeats]
    repeating = [operation for operation in offered if operation.repeats]
    chosen = chance.sample(stories, min(count, len(stories)))
    rounds = cycle(chance.sample(repeating, len(repeating)))
    filler = islice(rounds, count - len(chosen))

    return _with_different_pairs(
        [
            *chosen,
            *filler,
        ],
        chance,
    )


def _names_in(data: bytes, names: Collection[str]) -> frozenset[str]:
    text = data.lower()

    return frozenset(
        name
        for name in names
        if (
            (f".{stored_name(name).text}\0")  # well-actually: multi-line
            .lower()
            .encode()
        )
        in text
    )


def _field(fields: Collection[LatestFields], name: str) -> bytes:
    return b"".join(item.values.get(name, b"") for item in fields)


def _links(fields: LatestFields) -> set[ObjectId]:
    return {found.number for found in ids_in(b"".join(fields.values.values()))}


def _stored_objects(history: bytes) -> set[ObjectId]:
    rewards = latest_fields(history, f"{CLASSES}_Reward")
    caches = latest_fields(history, f"{CLASSES}_Artifact")
    owned = {container.entry.object_id for container in owned_containers(history)}
    direct = {
        linked for cache in owned & caches.keys() for linked in _links(caches[cache])
    }
    through_rewards = {
        linked
        for reward in direct & rewards.keys()
        for linked in _links(rewards[reward])
    }

    return direct | through_rewards


def story_progress(history: bytes) -> StoryProgress:
    known = read_loot().operations
    names = {operation.name for operation in known}
    earlier = {name for operation in known for name in operation.after}
    quests = {quest for operation in known for quest in operation.quests}
    narratives = latest_fields(history, f"{CLASSES}_HeroOpNarrativeManager").values()
    quest_manager = latest_fields(history, f"{CLASSES}_CodaQuestManager").values()
    projects = latest_fields(history, f"{CLASSES}_ProjectManager").values()
    listed = b"".join(_field(projects, name) for name in WAITING_LISTS)
    waiting = {found.number for found in ids_in(listed)} | _stored_objects(history)
    operations = latest_fields(history, f"{CLASSES}_HeroOp")
    pending = b"".join(
        fields.values.get("HeroOpNarrative", b"")
        for number, fields in operations.items()
        if number in waiting
    )

    return StoryProgress(
        completed=_names_in(_field(narratives, "CompletedNarratives"), names | earlier),
        waiting=_names_in(pending, names),
        quests=_names_in(_field(quest_manager, "FinishedQuestTemplates"), quests),
        roster=roster_ids(history).keys(),
        known_heroes=known_heroes(history),
        regions=unlocked_regions(history),
    )
