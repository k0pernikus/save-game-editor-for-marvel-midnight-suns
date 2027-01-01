from collections.abc import Mapping
from dataclasses import dataclass

from savegame_editor.battle.battle_hand import NO_BATTLE
from savegame_editor.paintings.gallery import WantedGallery
from savegame_editor.resources.catalogue import CATEGORIES, COMBAT_ITEMS, CONTAINERS
from savegame_editor.room_upgrades.upgrade_catalogue import ROOMS
from savegame_editor.room_upgrades.wanted_upgrades import WantedUpgrades
from savegame_window.editing.form import Form, changes

QUICK_ACTIONS = "Quick actions"
HEROES = "Decks and stats"
CARDS = "Card inventory"
CLOTHES = "Clothes"
BATTLE_HAND = "Battle"
OTHER_ROOMS = "Other rooms"
PAINTINGS = "All paintings"
WITHOUT_TITLE = ""


@dataclass(frozen=True, slots=True)
class PageGroup:
    title: str
    pages: tuple[str, ...]


PAGE_GROUPS = (
    PageGroup(title=WITHOUT_TITLE, pages=(QUICK_ACTIONS, BATTLE_HAND)),
    PageGroup(title="Items", pages=tuple(category.title for category in CATEGORIES)),
    PageGroup(title="Heroes", pages=(HEROES, CARDS, CLOTHES)),
    PageGroup(title="Abbey", pages=(*ROOMS, OTHER_ROOMS, PAINTINGS)),
)
PAGES = tuple(page for group in PAGE_GROUPS for page in group.pages)


def _changes_in_rooms(
    upgrades: WantedUpgrades, gallery: WantedGallery
) -> Mapping[str, int]:
    hung: list[str] = [frame.room for frame in gallery.changed_frames]
    changed = (*upgrades.added_upgrades, *upgrades.removed_upgrades)
    built = [upgrade.room for upgrade in changed]
    research = len(upgrades.finished_research) + upgrades.is_level_changed
    colored = ["Hunter's Quarters" for _ in upgrades.changed_colors]

    counts = {
        room: [
            *built,
            *hung,
            *colored,
            *(
                [
                    "Forge",
                ]
                * research
            ),
        ].count(room)
        for room in ROOMS
    }
    elsewhere = sum(room not in ROOMS for room in hung)

    return {
        **counts,
        OTHER_ROOMS: elsewhere,
    }


def change_counts(form: Form) -> Mapping[str, int]:
    wanted = changes(form)
    amounts = {
        category.title: sum(row.is_changed for row in form.rows_of(category.title))
        for category in CATEGORIES
    }
    if wanted.contents == "shuffled":
        amounts[CONTAINERS.title] += 1

    amounts[COMBAT_ITEMS.title] += len(wanted.equipment.changed)
    stock = sum(len(deck.changed_stock) for deck in wanted.decks)
    cards = sum(deck.change_count for deck in wanted.decks) - stock
    stats = sum(hero.change_count for hero in wanted.stats)
    worn = len(wanted.wardrobe.changed_garments)

    return {
        QUICK_ACTIONS: 0,
        **amounts,
        HEROES: cards + stats + worn,
        CARDS: stock,
        CLOTHES: len(wanted.wardrobe.gained),
        BATTLE_HAND: 0 if wanted.hand is NO_BATTLE else wanted.hand.change_count,
        PAINTINGS: len(wanted.gallery.added),
        **_changes_in_rooms(wanted.upgrades, wanted.gallery),
    }
