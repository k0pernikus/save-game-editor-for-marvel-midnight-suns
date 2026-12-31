from collections.abc import Iterator
from dataclasses import dataclass

from savegame_editor.containers.roster import HERO_LABELS
from savegame_editor.decks.owned_decks import NO_MODIFICATION, OwnedCard
from savegame_editor.decks.wanted_deck import WantedDeck
from savegame_editor.edited_copy.wanted_changes import ContainerContents
from savegame_editor.hero_stats.stat_rules import (
    NO_BALANCE,
    NO_FRIENDSHIP,
    STATS,
    HeroStats,
    WantedStats,
    shown_value,
)
from savegame_editor.resources.resource import SectionTitle
from savegame_window.editing.balance_text import balance_text
from savegame_window.editing.form import Form, Row, changes

NEEDED_BY_THE_LABEL: frozenset[SectionTitle] = frozenset(
    {
        "Essences",
        "Blueprints",
        "Keys",
        "Gamma Coils",
        "Intel Caches",
        "Artifacts",
    }
)


@dataclass(frozen=True, slots=True)
class Change:
    what: str
    before: str
    after: str


def _row_name(row: Row) -> str:
    if row.section in NEEDED_BY_THE_LABEL:
        return f"{row.section}, {row.resource.label}"

    return row.resource.label


def _card_text(owned: OwnedCard) -> str:
    parts = [
        owned.card.title,
    ]
    if owned.is_upgraded:
        parts.append("upgraded")

    if owned.modification != NO_MODIFICATION:
        parts.append(owned.modification.title)

    return ", ".join(parts)


def _content_changes(contents: ContainerContents) -> Iterator[Change]:
    if contents == "shuffled":
        yield Change(
            what="Contents of the containers", before="as saved", after=contents
        )


def _deck_changes(wanted: WantedDeck) -> Iterator[Change]:
    hero = HERO_LABELS[wanted.recorded.hero]
    for place in wanted.changed_places:
        yield Change(
            what=f"{hero}, card {place + 1}",
            before=_card_text(wanted.recorded.cards[place]),
            after=_card_text(wanted.cards[place]),
        )

    for spare in wanted.upgraded_rest:
        yield Change(
            what=f"{hero}, spare card",
            before=_card_text(spare),
            after=f"{_card_text(spare)}, upgraded",
        )


def _points(stats: HeroStats) -> str:
    if stats.friendship is NO_FRIENDSHIP:
        return "none"

    return str(stats.friendship.points)


def _balance(stats: HeroStats) -> str:
    if stats.balance is NO_BALANCE:
        return "none"

    return balance_text(stats.balance.value)


def _stat_changes(wanted: WantedStats) -> Iterator[Change]:
    hero = HERO_LABELS[wanted.recorded.hero]
    old, new = wanted.recorded, wanted.current
    entries = [
        Change(what="Level", before=str(old.level), after=str(new.level)),
        *(
            Change(
                what=stat.label,
                before=str(shown_value(old, stat)),
                after=str(shown_value(new, stat)),
            )
            for stat in STATS
        ),
        Change(what="Balance", before=_balance(old), after=_balance(new)),
        Change(what="Friendship points", before=_points(old), after=_points(new)),
        Change(
            what="Combat bonus",
            before=old.combat_bonus.title,
            after=new.combat_bonus.title,
        ),
    ]
    for entry in entries:
        if entry.before != entry.after:
            yield Change(
                what=f"{hero}, {entry.what}", before=entry.before, after=entry.after
            )


def change_list(form: Form) -> tuple[Change, ...]:
    wanted = changes(form)

    return (
        *(
            Change(what=_row_name(row), before=str(row.recorded), after=str(row.value))
            for row in form.rows
            if row.is_changed
        ),
        *_content_changes(wanted.contents),
        *(change for deck in wanted.decks for change in _deck_changes(deck)),
        *(change for hero in wanted.stats for change in _stat_changes(hero)),
    )
