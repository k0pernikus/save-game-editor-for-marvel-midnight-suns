from collections.abc import Mapping
from dataclasses import dataclass

from savegame_editor.inventory.asset_path import AssetPath, asset_in
from savegame_editor.resources.resource import (
    Resource,
    ResourceName,
    Section,
    SectionTitle,
)

FOLDER = "Environment/Strategy/Gifts"
PLENTY_OF_GIFTS = 10
BOOK_TITLES = {
    1: "Iron Man Fanfic Anthology",
    2: "The Unauthorized Biography of Captain Marvel",
    3: "Multidimensional Cyphers in Graviton Theory",
    4: "Burning Skies: Air Combat in WWII",
    5: "A Stoic Companion",
    6: "Tactics of the Ancients",
    7: "Human Anatomy: Volume IV",
    8: "Nineteenth Century Russian Poetry",
    9: "Practical Muay Thai",
    10: "Passion in the Moonlight",
    11: "Meat Market",
    12: "Madripoor in Pictures",
    13: "Growing Up with Trauma",
    14: "Serenity: Calming Your Inner Demon",
    15: "Advanced Photography",
    16: "Magic for Normies",
    17: "Dealing with Difficult Coworkers",
    18: "Premium Sketchbook",
    19: "Dark Beauty: A Gothic Coloring Book",
    20: "The Illustrated History of the Squadron Supreme",
    21: "Lessons in Leadership by Lt. Col. James Rhodes",
}
COMIC_TITLES = {
    1: "Tomb of Dracula #10",
    2: "Runaways #1",
    3: "X-Men (comic 3)",
    4: "Ghost Rider (comic 4)",
    5: "X-Men (comic 5)",
    6: "Tales of Suspense #39",
    7: "Strange Tales #110",
    8: "Captain Marvel #1 - 2012",
    9: "Amazing Fantasy #15",
    10: "Avengers #4",
    11: "The Incredible Hulk #181",
    12: "Ghost Rider (comic 12)",
}
UNTITLED: Mapping[int, str] = {}


@dataclass(frozen=True, slots=True)
class Series:
    section: SectionTitle
    folder: str
    asset: str
    label: str
    count: int
    titles: Mapping[int, str]

    def label_of(self, number: int) -> str:
        if number in self.titles:
            return self.titles[number]

        return f"{self.label} {number}"


SERIES = (
    Series(
        section="Books",
        folder="Books",
        asset="Book",
        label="Book",
        count=21,
        titles=BOOK_TITLES,
    ),
    Series(
        section="Candles",
        folder="Candles",
        asset="Candles",
        label="Candle",
        count=8,
        titles=UNTITLED,
    ),
    Series(
        section="Comics",
        folder="Comic",
        asset="Comic",
        label="Comic",
        count=12,
        titles=COMIC_TITLES,
    ),
    Series(
        section="Music boxes",
        folder="MusicBox",
        asset="MusicBox",
        label="Music box",
        count=8,
        titles=UNTITLED,
    ),
    Series(
        section="Snack boxes",
        folder="SnackBox",
        asset="SnackBox",
        label="Snack box",
        count=8,
        titles=UNTITLED,
    ),
)


def _gift(name: str, *, asset: AssetPath, label: str) -> Resource:
    return Resource(
        name=ResourceName(f"gift-{name.lower()}"),
        asset=asset,
        label=label,
        plenty=PLENTY_OF_GIFTS,
    )


def _numbered_gift(series: Series, number: int) -> Resource:
    asset = f"{series.asset}{number:02}"
    folder = f"/Game/Coda/{FOLDER}/{series.folder}"

    return _gift(
        asset,
        asset=asset_in(folder, asset=f"Collectable_Gift_{asset}"),
        label=series.label_of(number),
    )


def _abbey_item(asset: str, *, label: str) -> Resource:
    folder = f"/Game/Coda/{FOLDER}/AbbeyBased"

    return _gift(
        asset,
        asset=asset_in(folder, asset=f"Collectable_Gift_{asset}"),
        label=label,
    )


def _hero_comic(hero: str, *, code: str) -> Resource:
    folder = f"/Game/DLC_{hero}/{FOLDER}/Comic"

    return _gift(
        f"comic-{hero}",
        asset=asset_in(folder, asset=f"Collectable_Comic_HR_{code}"),
        label=f"Hero comic: {hero}",
    )


GIFT_SECTIONS = (
    *[
        Section(
            title=series.section,
            resources=tuple(
                _numbered_gift(series, number) for number in range(1, series.count + 1)
            ),
        )
        for series in SERIES
    ],
    Section(
        title="Abbey items",
        resources=(
            _abbey_item("CrystalBall", label="Crystal ball"),
            _abbey_item("Dagger", label="Dagger"),
            _abbey_item("Goblet", label="Goblet"),
            _abbey_item("PhotoFrame", label="Photo frame"),
            _abbey_item("RootBeer", label="Root beer"),
            _abbey_item("Skull", label="Skull"),
            _abbey_item("TaperCandle", label="Taper candle"),
            _abbey_item("Vase", label="Vase"),
        ),
    ),
    Section(
        title="Hero comics",
        resources=(
            _hero_comic("Deadpool", code="DDPL"),
            _hero_comic("Morbius", code="MBRS"),
            _hero_comic("Storm", code="STRM"),
            _hero_comic("Venom", code="VENM"),
        ),
    ),
)
