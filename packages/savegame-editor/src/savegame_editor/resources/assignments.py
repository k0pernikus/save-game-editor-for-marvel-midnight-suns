from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass

from savegame_editor.foundation.editor_error import EditorError
from savegame_editor.foundation.text_cut import cut
from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.resources.catalogue import (
    CATEGORIES,
    GIFTS,
    REAGENTS,
    RESOURCES,
)
from savegame_editor.resources.resource import Category, Resource, ResourceName

MAX_AMOUNT = 2**31 - 1

type Target = Resource | Category

TARGETS: Mapping[str, Target] = {
    "all-gifts": GIFTS,
    "all-reagents": REAGENTS,
} | {resource.name: resource for resource in RESOURCES}


class AssignmentError(EditorError):
    pass


class UnfoundResourceError(EditorError):
    pass


@dataclass(frozen=True, slots=True)
class Assignment:
    target: Target
    amount: int


def _is_amount(text: str) -> bool:
    return text.isascii() and text.isdigit() and int(text) <= MAX_AMOUNT


def parse_assignment(text: str) -> Assignment:
    parts = cut(text, "=")
    if not parts.matched or parts.before not in TARGETS:
        raise AssignmentError(
            f"{text!r}: use NAME=AMOUNT with one of {', '.join(TARGETS)}"
        )

    if not _is_amount(parts.after):
        raise AssignmentError(f"{text!r}: the amount must be 0 to {MAX_AMOUNT}")

    return Assignment(target=TARGETS[parts.before], amount=int(parts.after))


def found_resources(recorded_assets: Collection[AssetPath]) -> frozenset[ResourceName]:
    return frozenset(
        resource.name for resource in RESOURCES if resource.asset in recorded_assets
    )


def editable_resources(
    found: frozenset[ResourceName], *, add_unfound: bool
) -> frozenset[ResourceName]:
    return found | {
        resource.name
        for category in CATEGORIES
        for resource in category.resources
        if add_unfound or not category.must_be_found
    }


def _members(
    target: Target, editable: frozenset[ResourceName]
) -> frozenset[ResourceName]:
    match target:
        case Category():
            return editable & {resource.name for resource in target.resources}
        case Resource():
            return editable & {
                target.name,
            }


def _unfound_names(
    assignments: Iterable[Assignment], editable: frozenset[ResourceName]
) -> list[ResourceName]:
    named = {assignment.target for assignment in assignments}

    return [
        resource.name
        for resource in RESOURCES
        if resource in named and resource.name not in editable
    ]


def expand_assignments(
    assignments: Collection[Assignment], editable: frozenset[ResourceName]
) -> dict[ResourceName, int]:
    unfound = _unfound_names(assignments, editable)
    if unfound:
        raise UnfoundResourceError(
            f"not found in this save yet: {', '.join(unfound)}. "
            "Use --add-unfound to add them anyway."
        )

    wanted: dict[ResourceName, int] = {}
    for assignment in assignments:
        members = _members(assignment.target, editable)
        wanted |= dict.fromkeys(members, assignment.amount)

    return wanted


def asset_amounts(wanted: Mapping[ResourceName, int]) -> dict[AssetPath, int]:
    return {
        resource.asset: wanted[resource.name]
        for resource in RESOURCES
        if resource.name in wanted
    }
