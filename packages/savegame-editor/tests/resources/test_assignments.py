import pytest
from inventory_assertions import Version, history_of
from resource_assertions import assert_found, assert_wanted

from savegame_editor.inventory.amounts import current_amounts
from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.resources.assignments import (
    UnfoundResourceError,
    expand_assignments,
    found_resources,
    parse_assignment,
)
from savegame_editor.resources.resource import ResourceName

ARCANE_KEY = AssetPath(
    "/Game/Coda/Environment/Strategy/Collectibles/Containers/"
    "Collectable_ArcaneKey.Collectable_ArcaneKey"
)


@pytest.mark.unit
def test_all_reagents_leaves_unfound_reagents_out() -> None:
    wanted = expand_assignments(
        [
            parse_assignment("all-reagents=99"),
            parse_assignment("wolfsbane=7"),
        ],
        editable=frozenset(
            {
                ResourceName("credits"),
                ResourceName("nightshade"),
                ResourceName("wolfsbane"),
            }
        ),
    )

    assert_wanted(
        wanted,
        {
            ResourceName("nightshade"): 99,
            ResourceName("wolfsbane"): 7,
        },
    )


@pytest.mark.unit
def test_naming_an_unfound_resource_is_rejected() -> None:
    assignments = [
        parse_assignment("credits=5"),
        parse_assignment("everbloom=5"),
    ]

    with pytest.raises(UnfoundResourceError, match="yet: everbloom"):
        expand_assignments(
            assignments,
            editable=frozenset(
                {
                    ResourceName("credits"),
                }
            ),
        )


@pytest.mark.unit
def test_a_used_up_resource_still_counts_as_found() -> None:
    history = history_of(
        Version(
            previous=-1,
            amounts={
                ARCANE_KEY: 0,
            },
        )
    )

    assert_found(
        found_resources(current_amounts(history)),
        frozenset(
            {
                ResourceName("arcane-key"),
            }
        ),
    )
