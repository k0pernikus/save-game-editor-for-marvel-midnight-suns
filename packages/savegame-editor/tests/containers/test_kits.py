import pytest
from kit_assertions import assert_links_only_to_itself_and_heroes

from savegame_editor.containers.kits import kit_of
from savegame_editor.resources.catalogue import CONTAINERS
from savegame_editor.resources.resource import Resource


@pytest.mark.integration
@pytest.mark.parametrize("container", CONTAINERS.resources, ids=lambda item: item.name)
def test_every_offered_container_can_be_moved_into_another_save(
    container: Resource,
) -> None:
    assert_links_only_to_itself_and_heroes(kit_of(container.asset))
