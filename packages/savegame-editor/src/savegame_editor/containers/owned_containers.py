from savegame_editor.containers.listed_objects import ListedObject, listed_objects

CONTAINER_CLASSES = (
    "/Script/CodaGame.GameState_Artifact",
    "/Script/CodaGame.GameState_EnemyLoot",
)


def owned_containers(history: bytes) -> list[ListedObject]:
    return listed_objects(history, CONTAINER_CLASSES)
