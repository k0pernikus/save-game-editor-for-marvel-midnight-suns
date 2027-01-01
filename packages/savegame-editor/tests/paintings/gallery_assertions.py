from collections import Counter

from savegame_editor.paintings.gallery import EMPTY, WantedGallery, in_stock


def titles(gallery: WantedGallery) -> list[str]:
    return [
        "empty" if frame.picture is EMPTY else frame.picture.title
        for frame in gallery.usable_frames
    ]


def owned_copies(gallery: WantedGallery) -> dict[str, int]:
    hanging = Counter(
        frame.picture.name for frame in gallery.frames if frame.picture is not EMPTY
    )
    copies = Counter(in_stock(gallery)) + hanging

    return {name: count for name, count in copies.items() if count}


def assert_nothing_is_lost(before: WantedGallery, after: WantedGallery) -> None:
    assert owned_copies(after) == owned_copies(before)


def assert_repeats_evenly(gallery: WantedGallery) -> None:
    uses = Counter(titles(gallery)).values()
    assert max(uses) - min(uses) <= 1
