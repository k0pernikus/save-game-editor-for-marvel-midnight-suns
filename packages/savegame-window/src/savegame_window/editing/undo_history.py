from dataclasses import dataclass, replace

from savegame_editor.hero_stats.stat_rules import WantedStats
from savegame_window.editing.form import Form, changes

A_STEP_OF_ITS_OWN = sentinel("A_STEP_OF_ITS_OWN")
type EditedField = str | A_STEP_OF_ITS_OWN


@dataclass(frozen=True, slots=True)
class Step:
    before: Form
    field: EditedField


@dataclass(frozen=True, slots=True)
class UndoHistory:
    steps: tuple[Step, ...] = ()
    taken_back: tuple[Form, ...] = ()


@dataclass(frozen=True, slots=True)
class Moved:
    form: Form
    history: UndoHistory


def edited_stat(before: WantedStats, after: WantedStats) -> EditedField:
    old, new = before.current, after.current
    if old.combat_bonus != new.combat_bonus:
        return A_STEP_OF_ITS_OWN

    names = [
        name
        for name in {
            **old.bonuses,
            **new.bonuses,
        }
        if old.bonuses.get(name, 0) != new.bonuses.get(name, 0)
    ]
    others = {
        "level": old.level != new.level,
        "balance": old.balance != new.balance,
        "friendship": old.friendship != new.friendship,
    }
    edited = [
        *names,
        *(name for name, is_edited in others.items() if is_edited),
    ]
    if len(edited) != 1:
        return A_STEP_OF_ITS_OWN

    return f"{new.hero} {edited[0]}"


def with_step(history: UndoHistory, before: Form, field: EditedField) -> UndoHistory:
    is_same_field = bool(history.steps) and history.steps[-1].field == field
    if is_same_field and field is not A_STEP_OF_ITS_OWN:
        return replace(history, taken_back=())

    return UndoHistory(steps=(*history.steps, Step(before=before, field=field)))


def _as_shown(form: Form) -> Form:
    return replace(form, stats=changes(form).stats)


def undone(history: UndoHistory, form: Form) -> Moved:
    steps = history.steps
    while steps and _as_shown(steps[-1].before) == _as_shown(form):
        steps = steps[:-1]

    if not steps:
        return Moved(form=form, history=UndoHistory())

    return Moved(
        form=steps[-1].before,
        history=UndoHistory(steps=steps[:-1], taken_back=(*history.taken_back, form)),
    )


def redone(history: UndoHistory, form: Form) -> Moved:
    if not history.taken_back:
        return Moved(form=form, history=history)

    *earlier, last = history.taken_back

    return Moved(
        form=last,
        history=UndoHistory(
            steps=(*history.steps, Step(before=form, field=A_STEP_OF_ITS_OWN)),
            taken_back=tuple(earlier),
        ),
    )


def can_redo(history: UndoHistory) -> bool:
    return bool(history.taken_back)


def can_undo(history: UndoHistory, form: Form) -> bool:
    return any(_as_shown(step.before) != _as_shown(form) for step in history.steps)
