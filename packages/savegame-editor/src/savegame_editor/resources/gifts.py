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
BOOKS = (
    "Iron Man Fanfic Anthology",
    "The Unauthorized Biography of Captain Marvel",
    "Multidimensional Cyphers in Graviton Theory",
    "Burning Skies: Air Combat in WWII",
    "A Stoic Companion",
    "Tactics of the Ancients",
    "Human Anatomy: Volume IV",
    "Nineteenth Century Russian Poetry",
    "Practical Muay Thai",
    "Passion in the Moonlight",
    "Meat Market",
    "Madripoor in Pictures",
    "Growing Up With Trauma",
    "Serenity: Calming Your Inner Demon",
    "Advanced Photography",
    "Magic for Normies",
    "Dealing with Difficult Coworkers",
    "Premium Sketchbook",
    "Dark Beauty: A Gothic Coloring Book",
    "The Illustrated History of the Squadron Supreme",
    "Lessons in Leadership by Lt. Col. James Rhodes",
)
CANDLES = (
    "Candle (Beachy Waves)",
    "Candle (Bone)",
    "Candle (Freshly Mowed Grass)",
    "Candle (Grave Dirt)",
    "Candle (Jet Fuel)",
    "Candle (Night into Morning)",
    "Candle (Leather and Mahogany)",
    "Candle (Sports Car Interior)",
)
COMICS = (
    "Tomb of Dracula #10",
    "Runaways #1",
    "The Uncanny X-Men #160",
    "All New Ghost Rider #1",
    "The X-Men #4",
    "Tales of Suspense #39",
    "Strange Tales #110",
    "Captain Marvel #1 - 2012",
    "Amazing Fantasy #15",
    "Avengers #4",
    "The Incredible Hulk #181",
    "Ghost Rider #1",
)
MUSIC_BOXES = (
    "Music Box (A Little Girl's Dream)",
    "Music Box (Blood on Blood)",
    "Music Box (O Danny Boy)",
    "Music Box (Do It With Style)",
    "Music Box (Face It Tiger)",
    "Music Box (On the Slopes of Wundagore)",
    "Music Box (Transcendental Chimes)",
    "Music Box (Vivaldi: Spring)",
)
SNACK_BOXES = (
    "Snack Box (1000 Jelly Beans)",
    "Snack Box (Fresh and Fruity)",
    "Snack Box (Luxury Bites)",
    "Snack Box (Meat-o-phile)",
    "Snack Box (Premium MREs)",
    "Snack Box (Root Beers of Canada)",
    "Snack Box (Snax)",
    "Snack Box (World's Grossest Candy)",
)


@dataclass(frozen=True, slots=True)
class Series:
    section: SectionTitle
    folder: str
    asset: str
    titles: tuple[str, ...]


SERIES = (
    Series(section="Books", folder="Books", asset="Book", titles=BOOKS),
    Series(section="Candles", folder="Candles", asset="Candles", titles=CANDLES),
    Series(section="Comics", folder="Comic", asset="Comic", titles=COMICS),
    Series(
        section="Music boxes", folder="MusicBox", asset="MusicBox", titles=MUSIC_BOXES
    ),
    Series(
        section="Snack boxes", folder="SnackBox", asset="SnackBox", titles=SNACK_BOXES
    ),
)


def _gift(name: str, *, asset: AssetPath, label: str) -> Resource:
    return Resource(
        name=ResourceName(f"gift-{name.lower()}"),
        asset=asset,
        label=label,
        plenty=PLENTY_OF_GIFTS,
    )


def _numbered_gift(series: Series, number: int, title: str) -> Resource:
    asset = f"{series.asset}{number:02}"
    folder = f"/Game/Coda/{FOLDER}/{series.folder}"

    return _gift(
        asset,
        asset=asset_in(folder, asset=f"Collectable_Gift_{asset}"),
        label=title,
    )


def _abbey_item(asset: str, *, label: str) -> Resource:
    folder = f"/Game/Coda/{FOLDER}/AbbeyBased"

    return _gift(
        asset,
        asset=asset_in(folder, asset=f"Collectable_Gift_{asset}"),
        label=label,
    )


def _dlc_comic(hero: str, *, code: str, label: str) -> Resource:
    folder = f"/Game/DLC_{hero}/{FOLDER}/Comic"

    return _gift(
        f"comic-{hero}",
        asset=asset_in(folder, asset=f"Collectable_Comic_HR_{code}"),
        label=label,
    )


GIFT_SECTIONS = (
    *[
        Section(
            title=series.section,
            resources=tuple(
                _numbered_gift(series, number, title)
                for number, title in enumerate(series.titles, 1)
            ),
        )
        for series in SERIES
    ],
    Section(
        title="Abbey items",
        resources=(
            _abbey_item("CrystalBall", label="Crystal Ball"),
            _abbey_item("Dagger", label="Dagger"),
            _abbey_item("Goblet", label="Goblet"),
            _abbey_item("PhotoFrame", label="Photo Frame"),
            _abbey_item("RootBeer", label="Bottle of 18 year Aged Root Beer"),
            _abbey_item("Skull", label="Skull"),
            _abbey_item("TaperCandle", label="Tapered Candle"),
            _abbey_item("Vase", label="Vase"),
        ),
    ),
    Section(
        title="DLC comics",
        resources=(
            _dlc_comic("Deadpool", code="DDPL", label="New Mutants #98"),
            _dlc_comic("Morbius", code="MBRS", label="The Amazing Spider-Man #101"),
            _dlc_comic("Storm", code="STRM", label="Giant Size X-Men #1"),
            _dlc_comic("Venom", code="VENM", label="The Amazing Spider-Man #299"),
        ),
    ),
)
