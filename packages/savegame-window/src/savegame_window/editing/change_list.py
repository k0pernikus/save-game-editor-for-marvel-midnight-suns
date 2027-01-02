from collections.abc import Iterator
from dataclasses import dataclass

from savegame_editor.battle.battle_hand import NO_BATTLE, BattleHand
from savegame_editor.battle.hero_combos import COMBO_TITLE, combo_text
from savegame_editor.combat_items.equipment import WantedEquipment
from savegame_editor.containers.kits import PLAYER
from savegame_editor.containers.roster import HERO_LABELS
from savegame_editor.decks.card_stock import card_stocks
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
from savegame_editor.hunter_gear.wanted_gear import WantedGear
from savegame_editor.paintings.gallery import EMPTY, Picture, WantedGallery
from savegame_editor.resources.paintings import read_paintings
from savegame_editor.resources.resource import SectionTitle
from savegame_editor.room_upgrades.wanted_upgrades import WantedUpgrades
from savegame_editor.wardrobe.clothes import Piece
from savegame_editor.wardrobe.wanted_wardrobe import WantedWardrobe
from savegame_window.editing.balance_text import balance_text
from savegame_window.editing.bonus_menu import bonus_label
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


def _stock_changes(wanted: WantedDeck) -> Iterator[Change]:
    hero = HERO_LABELS[wanted.recorded.hero]
    for stock in card_stocks(wanted):
        if stock.card in wanted.changed_stock:
            lost = ", ".join(stock.lost_modifications)
            yield Change(
                what=f"{hero}, copies of {stock.card.title}",
                before=str(stock.recorded),
                after=f"{stock.amount}, without {lost}" if lost else str(stock.amount),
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
            before=bonus_label(old.combat_bonus),
            after=bonus_label(new.combat_bonus),
        ),
    ]
    for entry in entries:
        if entry.before != entry.after:
            yield Change(
                what=f"{hero}, {entry.what}", before=entry.before, after=entry.after
            )


def _picture_text(picture: Picture) -> str:
    if picture is EMPTY:
        return "empty"

    return picture.title


def _gallery_changes(wanted: WantedGallery) -> Iterator[Change]:
    for painting in read_paintings():
        if painting.name in wanted.added:
            yield Change(
                what=f"Painting, {painting.title}", before="not found", after="yours"
            )

    before = {frame.object_id: frame.picture for frame in wanted.recorded}
    for frame in wanted.changed_frames:
        yield Change(
            what=f"{frame.room}, {frame.label}",
            before=_picture_text(before[frame.object_id]),
            after=_picture_text(frame.picture),
        )


def _upgrade_changes(wanted: WantedUpgrades) -> Iterator[Change]:
    for upgrade in wanted.added_upgrades:
        yield Change(
            what=f"{upgrade.room}, {upgrade.title}", before="not built", after="built"
        )

    for upgrade in wanted.removed_upgrades:
        yield Change(
            what=f"{upgrade.room}, {upgrade.title}", before="built", after="not built"
        )

    for research in wanted.finished_research:
        yield Change(
            what=f"Research, {research.title}", before="open", after="finished"
        )

    if wanted.is_level_changed:
        yield Change(
            what="Research level",
            before=str(wanted.recorded_level),
            after=str(wanted.level),
        )

    for color in wanted.changed_colors:
        yield Change(
            what=f"{color.piece} color",
            before=wanted.recorded_colors[color.piece].title,
            after=color.title,
        )


def _piece_text(piece: Piece) -> str:
    kind = piece.kind.lower()
    if kind in piece.title.lower():
        return piece.title

    return f"{kind} {piece.title}"


def _wardrobe_changes(wanted: WantedWardrobe) -> Iterator[Change]:
    for piece in wanted.gained_pieces:
        yield Change(
            what=f"{HERO_LABELS[piece.hero]}, {_piece_text(piece)}",
            before="costs gloss" if piece.path in wanted.unpaid else "locked",
            after="yours",
        )

    for change in wanted.changed_garments:
        yield Change(
            what=f"{HERO_LABELS[change.hero]}, wears as {change.garment.lower()}",
            before=change.before.title,
            after=change.after.title,
        )


def _gear_changes(wanted: WantedGear) -> Iterator[Change]:
    for gear in wanted.added:
        yield Change(
            what=f"{HERO_LABELS[PLAYER]}, {gear.title}", before="locked", after="yours"
        )

    for change in wanted.changed:
        yield Change(
            what=f"{HERO_LABELS[PLAYER]}, {change.after.slot.lower()}",
            before=change.before.title,
            after=change.after.title,
        )


def _equipment_changes(wanted: WantedEquipment) -> Iterator[Change]:
    for number, (before, now) in enumerate(
        zip(wanted.recorded, wanted.current, strict=True), start=1
    ):
        if before != now:
            yield Change(
                what=f"Equipped item {number}", before=before.label, after=now.label
            )


def _hand_changes(wanted: BattleHand) -> Iterator[Change]:
    if wanted is NO_BATTLE:
        return

    for added in wanted.added:
        yield Change(
            what=f"Battle, {added.special.title}", before="not there", after="hand"
        )

    for value in wanted.values.changes:
        yield Change(
            what=f"Battle, {value.what}", before=value.before, after=value.after
        )

    before = {combo.card: combo for combo in wanted.recorded_combos}
    for combo in wanted.changed_combos:
        yield Change(
            what=f"Battle, {COMBO_TITLE}",
            before=combo_text(before[combo.card], wanted.values.current),
            after=combo_text(combo, wanted.values.current),
        )

    for moved in wanted.moved_cards:
        yield Change(
            what=f"Battle, {moved.card.title}",
            before=moved.before.lower(),
            after=moved.after.lower(),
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
        *(change for deck in wanted.decks for change in _stock_changes(deck)),
        *(change for hero in wanted.stats for change in _stat_changes(hero)),
        *_gear_changes(wanted.gear),
        *_wardrobe_changes(wanted.wardrobe),
        *_upgrade_changes(wanted.upgrades),
        *_gallery_changes(wanted.gallery),
        *_hand_changes(wanted.hand),
        *_equipment_changes(wanted.equipment),
    )
