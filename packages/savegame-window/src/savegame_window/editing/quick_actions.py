from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from random import Random

from savegame_editor.decks.card_stock import with_every_card
from savegame_editor.decks.wanted_deck import with_random_modifications
from savegame_editor.hero_stats.stat_rules import (
    HIGHEST_LEVEL,
    NO_FRIENDSHIP,
    WantedStats,
    points_needed,
    with_friendship_points,
    with_level,
)
from savegame_editor.hunter_gear.wanted_gear import with_every_collar
from savegame_editor.paintings.gallery import (
    EVERY_ROOM,
    with_empty_frames_filled,
    with_every_painting,
)
from savegame_editor.resources.catalogue import COMBAT_ITEMS, CONTAINERS, GIFTS
from savegame_editor.room_upgrades.upgrade_catalogue import ROOMS
from savegame_editor.room_upgrades.wanted_upgrades import (
    OWN_ROOM,
    missing_research,
    with_available_upgrades_of,
)
from savegame_editor.wardrobe.wanted_wardrobe import (
    Group,
    pieces_to_unlock,
    with_unlocked,
)
from savegame_window.editing.form import (
    Form,
    changes,
    with_clothes,
    with_every_deck_upgraded,
    with_gear,
    with_rooms,
)

MOST_NEEDED_CONTAINERS = 3
PLURALS = {
    "hero": "heroes",
}


@dataclass(frozen=True, slots=True)
class Options:
    random: Random
    includes_rewards: bool = False


type Apply = Callable[
    [
        Form,
        Options,
    ],
    Form,
]


@dataclass(frozen=True, slots=True)
class QuickAction:
    title: str
    verb: str
    unit: str
    apply: Apply
    note: str = ""
    is_ticked_at_first: bool = True


@dataclass(frozen=True, slots=True)
class ActionGroup:
    title: str
    actions: tuple[QuickAction, ...]


def _with_raised(form: Form, categories: frozenset[str]) -> Form:
    return replace(
        form,
        rows=tuple(
            replace(row, value=max(row.value, row.resource.plenty))
            if row.enabled and row.category in categories
            else row
            for row in form.rows
        ),
    )


def _with_amounts(form: Form, _: Options) -> Form:
    return _with_raised(form, frozenset(("Resources", "Reagents", COMBAT_ITEMS.title)))


def _with_gifts(form: Form, _: Options) -> Form:
    return _with_raised(form, frozenset((GIFTS.title,)))


def _with_containers(form: Form, _: Options) -> Form:
    return replace(
        form,
        rows=tuple(
            replace(row, value=max(row.value, MOST_NEEDED_CONTAINERS))
            if row.category == CONTAINERS.title
            else row
            for row in form.rows
        ),
    )


def _with_upgraded_cards(form: Form, _: Options) -> Form:
    return with_every_deck_upgraded(form)


def _with_modifications(form: Form, options: Options) -> Form:
    return replace(
        form,
        decks=tuple(
            with_random_modifications(deck, options.random) for deck in form.decks
        ),
    )


def _with_all_cards(form: Form, _: Options) -> Form:
    return replace(form, decks=tuple(with_every_card(deck) for deck in form.decks))


def _with_collars(form: Form, _: Options) -> Form:
    return with_gear(form, with_every_collar(form.gear))


def _with_highest_level(form: Form, _: Options) -> Form:
    return replace(
        form,
        stats=tuple(
            hero
            if hero.current.level >= HIGHEST_LEVEL
            else replace(
                hero, current=with_level(hero.recorded, hero.current, HIGHEST_LEVEL)
            )
            for hero in form.stats
        ),
    )


def _befriended(hero: WantedStats) -> WantedStats:
    friendship = hero.recorded.friendship
    if friendship is NO_FRIENDSHIP:
        return hero

    points = max(points_needed(friendship.level), friendship.points)

    return replace(
        hero, current=with_friendship_points(hero.recorded, hero.current, points)
    )


def _with_friendship(form: Form, _: Options) -> Form:
    return replace(form, stats=tuple(_befriended(hero) for hero in form.stats))


def _with_clothes(form: Form, options: Options) -> Form:
    wanted = form.wardrobe
    group: Group = "Everything" if options.includes_rewards else "No challenges"

    return with_clothes(form, with_unlocked(wanted, wanted.heroes, group))


def _with_paintings(form: Form, _: Options) -> Form:
    return replace(form, gallery=with_every_painting(form.gallery))


def _with_own_room(form: Form, _: Options) -> Form:
    upgrades = with_available_upgrades_of(form.upgrades, OWN_ROOM)

    return with_rooms(form, form.gallery, upgrades)


def _with_other_rooms(form: Form, _: Options) -> Form:
    upgrades = form.upgrades
    for room in ROOMS.values():
        if room != OWN_ROOM:
            upgrades = with_available_upgrades_of(upgrades, room)

    return with_rooms(form, form.gallery, upgrades)


def _with_filled_frames(form: Form, options: Options) -> Form:
    return replace(
        form,
        gallery=with_empty_frames_filled(form.gallery, EVERY_ROOM, options.random),
    )


ACTION_GROUPS = (
    ActionGroup(
        title="Inventory",
        actions=(
            QuickAction(
                title="Raise resources, reagents and combat items",
                verb="Raise",
                unit="amount",
                apply=_with_amounts,
            ),
            QuickAction(
                title="Grant all gifts",
                verb="Grant",
                unit="gift",
                apply=_with_gifts,
                note="at least 10 of each",
            ),
            QuickAction(
                title="Grant gamma coils, intel caches and artifacts",
                verb="Grant",
                unit="kind",
                apply=_with_containers,
                note=f"at least {MOST_NEEDED_CONTAINERS} of each",
            ),
        ),
    ),
    ActionGroup(
        title="Heroes",
        actions=(
            QuickAction(
                title="Upgrade all cards",
                verb="Upgrade",
                unit="card",
                apply=_with_upgraded_cards,
            ),
            QuickAction(
                title="Add random modifications",
                verb="Add",
                unit="card",
                apply=_with_modifications,
                note="only cards without one",
            ),
            QuickAction(
                title="Fill up friendship points",
                verb="Fill",
                unit="hero",
                apply=_with_friendship,
            ),
            QuickAction(
                title="Raise all heroes to the highest level",
                verb="Raise",
                unit="hero",
                apply=_with_highest_level,
                is_ticked_at_first=False,
            ),
            QuickAction(
                title="Grant all cards",
                verb="Grant",
                unit="card",
                apply=_with_all_cards,
                note="no Legendary ones",
                is_ticked_at_first=False,
            ),
            QuickAction(
                title="Unlock all collars",
                verb="Unlock",
                unit="collar",
                apply=_with_collars,
                is_ticked_at_first=False,
            ),
        ),
    ),
    ActionGroup(
        title="Abbey upgrades",
        actions=(
            QuickAction(
                title="Upgrade the Forge, War Room and Yard",
                verb="Upgrade",
                unit="upgrade",
                apply=_with_other_rooms,
            ),
        ),
    ),
    ActionGroup(
        title="Cosmetics",
        actions=(
            QuickAction(
                title="Unlock clothes",
                verb="Unlock",
                unit="item",
                apply=_with_clothes,
            ),
            QuickAction(
                title="Grant all paintings",
                verb="Grant",
                unit="painting",
                apply=_with_paintings,
            ),
            QuickAction(
                title="Furnish the Hunter's Quarters",
                verb="Furnish",
                unit="piece",
                apply=_with_own_room,
            ),
            QuickAction(
                title="Fill all empty frames",
                verb="Fill",
                unit="frame",
                apply=_with_filled_frames,
            ),
        ),
    ),
)
ACTIONS = tuple(action for group in ACTION_GROUPS for action in group.actions)


def with_actions(form: Form, actions: Iterable[QuickAction], options: Options) -> Form:
    for action in actions:
        form = action.apply(form, options)

    return form


def _count(action: QuickAction, before: Form, after: Form) -> int:
    if action.apply is _with_highest_level:
        return sum(hero.current.level < HIGHEST_LEVEL for hero in before.stats)

    return changes(after).count - changes(before).count


def _counted(count: int, unit: str) -> str:
    if count == 1:
        return f"1 {unit}"

    return f"{count} {PLURALS.get(unit, f'{unit}s')}"


def has_locked_rewards(form: Form) -> bool:
    wanted = form.wardrobe
    every = pieces_to_unlock(wanted, wanted.heroes, "Everything")

    return len(every) > len(pieces_to_unlock(wanted, wanted.heroes, "No challenges"))


def what_is_left(action: QuickAction, form: Form, *, includes_rewards: bool) -> str:
    options = Options(random=Random(0), includes_rewards=includes_rewards)
    after = action.apply(form, options)
    if after == form:
        return ""

    parts = [
        _counted(_count(action, form, after), action.unit),
    ]
    if action.note:
        parts.append(action.note)

    if action.apply is _with_other_rooms:
        parts.append(f"{missing_research(form.upgrades)} more need research")

    return ", ".join(parts)
