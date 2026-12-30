from savegame_editor.containers.kits import Kit
from savegame_editor.containers.object_ids import ids_in


def assert_links_only_to_itself_and_heroes(actual_kit: Kit) -> None:
    known = {item.object_id for item in actual_kit.objects} | actual_kit.heroes.keys()
    unknown = {
        found.number
        for item in actual_kit.objects
        for found in ids_in(item.data)
        if found.number > 0 and found.number not in known
    }
    assert not unknown, f"expected no links out of the container, got {unknown}"
