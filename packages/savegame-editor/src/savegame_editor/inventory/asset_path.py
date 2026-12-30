from typing import NewType

AssetPath = NewType("AssetPath", str)


def asset_in(folder: str, *, asset: str) -> AssetPath:
    return AssetPath(f"{folder}/{asset}.{asset}")
