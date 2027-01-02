from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace

from savegame_editor.battle.battle_hand import NO_BATTLE, BattleHand
from savegame_editor.combat_items.equipment import WantedEquipment
from savegame_editor.decks.owned_decks import Deck
from savegame_editor.decks.wanted_deck import (
    WantedDeck,
    unchanged,
    with_every_upgrade,
)
from savegame_editor.edited_copy.wanted_changes import (
    ContainerContents,
    WantedChanges,
)
from savegame_editor.hero_stats.stat_rules import HeroStats, WantedStats
from savegame_editor.hunter_gear.wanted_gear import WantedGear
from savegame_editor.paintings.gallery import WantedGallery, with_built_upgrades
from savegame_editor.resources.catalogue import CATEGORIES, CONTAINERS
from savegame_editor.resources.resource import (
    CategoryTitle,
    Resource,
    ResourceName,
    SectionTitle,
)
from savegame_editor.room_upgrades.wanted_upgrades import WantedUpgrades
from savegame_editor.wardrobe.wanted_wardrobe import WantedWardrobe


@dataclass(frozen=True, slots=True)
class Row:
    resource: Resource
    category: CategoryTitle
    section: SectionTitle
    recorded: int
    value: int
    enabled: bool
    carried: int = 0

    @property
    def is_changed(self) -> bool:
        return self.value != self.recorded


@dataclass(frozen=True, slots=True)
class Form:
    rows: tuple[Row, ...]
    contents: ContainerContents = "kept"
    decks: tuple[WantedDeck, ...] = ()
    is_unfound_card_offered: bool = False
    stats: tuple[WantedStats, ...] = ()
    gallery: WantedGallery = field(default_factory=WantedGallery)
    upgrades: WantedUpgrades = field(default_factory=WantedUpgrades)
    wardrobe: WantedWardrobe = field(default_factory=WantedWardrobe)
    hand: BattleHand = NO_BATTLE
    equipment: WantedEquipment = field(default_factory=WantedEquipment)
    gear: WantedGear = field(default_factory=WantedGear)
    is_unearned_collar_offered: bool = False

    @property
    def can_shuffle(self) -> bool:
        owned = [row for row in self.rows_of(CONTAINERS.title) if row.recorded > 0]

        return bool(owned) and self.contents == "kept"

    def rows_of(self, category: CategoryTitle) -> list[Row]:
        return [row for row in self.rows if row.category == category]


def opened_form(
    recorded: Mapping[ResourceName, int],
    carried: Mapping[ResourceName, int],
    decks: Sequence[Deck],
    stats: Sequence[HeroStats],
) -> Form:
    return Form(
        stats=tuple(WantedStats(recorded=hero, current=hero) for hero in stats),
        decks=tuple(unchanged(deck) for deck in decks),
        rows=tuple(
            Row(
                resource=resource,
                category=category.title,
                section=section.title,
                recorded=recorded.get(resource.name, 0),
                value=recorded.get(resource.name, 0),
                enabled=resource.name in recorded or not category.must_be_found,
                carried=carried.get(resource.name, 0),
            )
            for category in CATEGORIES
            for section in category.sections
            for resource in section.resources
        ),
    )


def with_value(form: Form, name: ResourceName, value: int) -> Form:
    return replace(
        form,
        rows=tuple(
            replace(row, value=value) if row.resource.name == name else row
            for row in form.rows
        ),
    )


def with_unfound_enabled(form: Form, category: CategoryTitle) -> Form:
    return replace(
        form,
        rows=tuple(
            replace(row, enabled=row.enabled or row.category == category)
            for row in form.rows
        ),
    )


def with_deck(form: Form, wanted: WantedDeck) -> Form:
    return replace(
        form,
        decks=tuple(
            wanted if deck.recorded.hero == wanted.recorded.hero else deck
            for deck in form.decks
        ),
    )


def with_decks(form: Form, wanted: tuple[WantedDeck, ...]) -> Form:
    return replace(form, decks=wanted)


def with_stats(form: Form, wanted: WantedStats) -> Form:
    return replace(
        form,
        stats=tuple(
            wanted if hero.recorded.hero == wanted.recorded.hero else hero
            for hero in form.stats
        ),
    )


def with_every_deck_upgraded(form: Form) -> Form:
    return replace(form, decks=tuple(with_every_upgrade(deck) for deck in form.decks))


def with_unfound_cards_offered(form: Form, *, is_offered: bool) -> Form:
    return replace(form, is_unfound_card_offered=is_offered)


def with_rooms(form: Form, gallery: WantedGallery, upgrades: WantedUpgrades) -> Form:
    built = upgrades.built | upgrades.added

    return replace(form, gallery=with_built_upgrades(gallery, built), upgrades=upgrades)


def with_clothes(form: Form, wanted: WantedWardrobe) -> Form:
    return replace(form, wardrobe=wanted)


def with_hand(form: Form, wanted: BattleHand) -> Form:
    return replace(form, hand=wanted)


def with_gear(form: Form, wanted: WantedGear) -> Form:
    return replace(form, gear=wanted)


def with_unearned_collars_offered(form: Form, *, is_offered: bool) -> Form:
    return replace(form, is_unearned_collar_offered=is_offered)


def with_equipment(form: Form, wanted: WantedEquipment) -> Form:
    equipped = [item.asset for item in wanted.current]

    return replace(
        form,
        equipment=wanted,
        rows=tuple(
            replace(row, carried=equipped.count(row.resource.asset))
            for row in form.rows
        ),
    )


def with_shuffled_contents(form: Form) -> Form:
    return replace(form, contents="shuffled")


def changes(form: Form) -> WantedChanges:
    return WantedChanges(
        amounts={row.resource.name: row.value for row in form.rows if row.is_changed},
        contents=form.contents,
        decks=tuple(deck for deck in form.decks if deck.change_count),
        stats=tuple(hero for hero in form.stats if hero.change_count),
        gallery=form.gallery,
        upgrades=form.upgrades,
        wardrobe=form.wardrobe,
        hand=form.hand,
        equipment=form.equipment,
        gear=form.gear,
    )
