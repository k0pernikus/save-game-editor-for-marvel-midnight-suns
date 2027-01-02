from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import wx

from savegame_editor.battle.battle_hand import WantedHand
from savegame_editor.combat_items.equipment import WantedEquipment
from savegame_editor.decks.wanted_deck import WantedDeck
from savegame_editor.edited_copy.modified_copy import WrittenCopy, write_modified_copy
from savegame_editor.foundation.editor_error import EditorError
from savegame_editor.hero_stats.stat_rules import WantedStats
from savegame_editor.hunter_gear.wanted_gear import WantedGear
from savegame_editor.paintings.gallery import WantedGallery
from savegame_editor.resources.resource import CategoryTitle, ResourceName
from savegame_editor.room_upgrades.wanted_upgrades import WantedUpgrades
from savegame_editor.save_folder.campaign_saves import (
    CampaignSave,
    ListedSave,
    UnreadableSave,
    list_campaign_saves,
)
from savegame_editor.save_folder.game_folder import saves_below
from savegame_editor.wardrobe.wanted_wardrobe import WantedWardrobe
from savegame_window.editing.change_list import change_list
from savegame_window.editing.form import (
    Form,
    changes,
    opened_form,
    with_clothes,
    with_deck,
    with_decks,
    with_equipment,
    with_every_deck_upgraded,
    with_gear,
    with_hand,
    with_rooms,
    with_shuffled_contents,
    with_stats,
    with_unearned_collars_offered,
    with_unfound_cards_offered,
    with_unfound_enabled,
    with_value,
)
from savegame_window.editing.labels import (
    OPEN_FILE,
    OPEN_SAVE,
    OPENED_SAVE,
    letter,
)
from savegame_window.editing.open_save import (
    OpenSave,
    open_save,
)
from savegame_window.editing.undo_history import (
    A_STEP_OF_ITS_OWN,
    EditedField,
    UndoHistory,
    can_redo,
    can_undo,
    edited_stat,
    redone,
    undone,
    with_step,
)
from savegame_window.window.areas import Area, go_to_area
from savegame_window.window.background_work import run_in_background
from savegame_window.window.edit_pane import EditActions, EditPane, Steps
from savegame_window.window.focus import (
    NO_FOCUS,
    focus_kept,
    focused_window,
    return_focus,
)
from savegame_window.window.preview_dialog import PreviewDialog
from savegame_window.window.save_bar import SaveBar
from savegame_window.window.save_list import SaveList
from savegame_window.window.shortcuts import (
    Shortcut,
    use_shortcuts,
    with_alt,
    with_ctrl,
    with_ctrl_shift,
    with_key,
    with_shift,
)
from savegame_window.window.unsaved_dialog import ask_about_changes

TITLE = "Totally Legit Savegame Editor for Marvel's Midnight Suns"
GAP = 12
WINDOW_WIDTH = 1340
WINDOW_HEIGHT = 860
SMALLEST_WIDTH = 1200
SMALLEST_HEIGHT = 480
RESIZING_ENDS_AFTER = 250
DIGITS = "1234567890"
NO_SAVE_OPEN = sentinel("NO_SAVE_OPEN")
NO_COPY_YET = sentinel("NO_COPY_YET")
FILE_KINDS = "Saves (*.sav)|*.sav|All files (*.*)|*.*"


@dataclass(frozen=True, slots=True)
class FoundSaves:
    saves: tuple[ListedSave, ...] = ()
    reason: str = ""


def _find_saves(folder: Path) -> FoundSaves:
    try:
        saves = list_campaign_saves(saves_below(folder))
    except (EditorError, OSError) as error:
        return FoundSaves(reason=str(error))

    return FoundSaves(saves=tuple(saves), reason=f"{folder} has none")


def _save_at(file: Path) -> FoundSaves:
    try:
        saves = list_campaign_saves(
            [
                file,
            ]
        )
    except OSError as error:
        return FoundSaves(reason=str(error))

    return FoundSaves(
        saves=tuple(saves), reason=f"{file} is not a save of Marvel's Midnight Suns."
    )


def _form_of(opened: OpenSave) -> Form:
    form = opened_form(opened.recorded, opened.carried, opened.decks, opened.stats)

    rooms = with_rooms(form, opened.gallery, opened.upgrades)

    dressed = with_clothes(rooms, opened.wardrobe)

    armed = with_equipment(with_hand(dressed, opened.hand), opened.equipment)

    return with_gear(armed, opened.gear)


class EditorWindow(wx.Frame):
    def __init__(self, folder: Path, title: str) -> None:
        super().__init__(None, title=title)
        self.plain_title = title
        self.folder = folder
        self.in_the_game: frozenset[Path] = frozenset()
        self.picked_files: tuple[Path, ...] = ()
        self.opened: OpenSave | NO_SAVE_OPEN = NO_SAVE_OPEN
        self.form = Form(rows=())
        self.history = UndoHistory()
        self.last_copy: Path | NO_COPY_YET = NO_COPY_YET
        self.is_busy = False
        self.focused: wx.Window | NO_FOCUS = NO_FOCUS
        panel = wx.Panel(self)
        self.saves = SaveBar(
            panel,
            self._pick,
            self._choose_folder,
            self._go_back,
            self._ask_for_a_file,
        )
        self.all_saves = SaveList(panel, self._pick, self._ask_for_a_file)
        self.editing = EditPane(
            panel,
            EditActions(
                edit=self._edit,
                enable=self._enable,
                change_deck=self._change_deck,
                change_decks=self._change_decks,
                change_stats=self._change_stats,
                change_gallery=self._change_gallery,
                change_upgrades=self._change_upgrades,
                change_wardrobe=self._change_wardrobe,
                change_equipment=self._change_equipment,
                change_gear=self._change_gear,
                offer_unearned_collars=self._offer_unearned_collars,
                change_hand=self._change_hand,
                offer_unfound_cards=self._offer_unfound_cards,
                upgrade_every_deck=self._upgrade_every_deck,
                change_form=self._change_form,
                shuffle=self._shuffle,
                preview=self._preview,
                undo=self._undo,
                redo=self._redo,
                undo_all=self._undo_all,
                save=self._save_changes,
            ),
        )
        gap = self.FromDIP(GAP)
        rows = wx.BoxSizer(wx.VERTICAL)
        rows.Add(self.saves, 0, wx.EXPAND | wx.ALL, gap)
        rows.Add(self.all_saves, 1, wx.EXPAND | wx.ALL, gap)
        rows.Add(self.editing, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, gap)
        self.rows = rows
        panel.SetSizer(rows)
        self.areas = (
            Area(window=self.saves, start=self.saves.start, is_usable=lambda: True),
            Area(
                window=self.all_saves,
                start=self.all_saves.start,
                is_usable=lambda: True,
            ),
            Area(
                window=self.editing.list,
                start=self.editing.list.SetFocus,
                is_usable=lambda: True,
            ),
            Area(
                window=self.editing.book,
                start=self.editing.start,
                is_usable=lambda: True,
            ),
            Area(
                window=self.editing.bottom,
                start=self.editing.start_buttons,
                is_usable=self.editing.has_button_to_press,
            ),
        )
        self.SetClientSize(self.FromDIP(wx.Size(WINDOW_WIDTH, WINDOW_HEIGHT)))
        self.SetMinSize(self.FromDIP(wx.Size(SMALLEST_WIDTH, SMALLEST_HEIGHT)))
        self.Bind(wx.EVT_CLOSE, self._close)
        use_shortcuts(self, self._shortcuts())
        self.Bind(wx.EVT_ACTIVATE, self._return_to_window)
        self.resizing = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, lambda _: self.Refresh(), self.resizing)
        self.Bind(wx.EVT_SIZE, self._redraw_after_resizing)
        self._refresh_list()
        self._return_to_saves()

    def _shortcuts(self) -> list[Shortcut]:
        editing = self.editing
        digits = [
            with_ctrl(ord(digit), self._in_editor(editing.go_to_page, number))
            for number, digit in enumerate(DIGITS)
        ]
        buttons = [
            with_alt(pressed, partial(self._use_letter, pressed))
            for pressed in (*editing.button_letters(), letter(OPEN_SAVE))
        ]

        return [
            *digits,
            *buttons,
            with_ctrl(wx.WXK_TAB, self._in_editor(editing.move_page, 1)),
            with_ctrl_shift(wx.WXK_TAB, self._in_editor(editing.move_page, -1)),
            with_ctrl(wx.WXK_PAGEDOWN, self._in_editor(editing.move_beside, 1)),
            with_ctrl(wx.WXK_PAGEUP, self._in_editor(editing.move_beside, -1)),
            with_key(wx.WXK_F6, lambda: self._go_to_area(1)),
            with_shift(wx.WXK_F6, lambda: self._go_to_area(-1)),
            with_ctrl(ord("O"), self._ask_for_a_file),
            with_ctrl(ord("W"), self._in_editor(self._go_back)),
            with_ctrl(ord("F"), self._in_editor(editing.find)),
            with_ctrl(ord("S"), self._in_editor(self._save_changes)),
            with_ctrl(ord("Z"), self._undo),
            with_ctrl(ord("Y"), self._redo),
            with_alt(letter(OPENED_SAVE), self._go_to_saves),
        ]

    def _in_editor[**Given](
        self,
        action: Callable[Given, None],
        *given: Given.args,
        **named: Given.kwargs,
    ) -> Callable[[], None]:
        def act() -> None:
            if self.editing.is_open and not self.is_busy:
                action(*given, **named)

        return act

    def _use_letter(self, pressed: str) -> None:
        if self.opened is not NO_SAVE_OPEN:
            self._in_editor(self.editing.use_letter, pressed)()

            return

        if pressed == letter(OPEN_FILE):
            self._ask_for_a_file()

            return

        if self.is_starting and pressed == letter(OPEN_SAVE):
            self.all_saves.use_letter()

    def _go_to_saves(self) -> None:
        if self.is_busy:
            return

        if self.is_starting:
            self.all_saves.start()

            return

        self.saves.use_letter()

    def _return_to_saves(self) -> None:
        if self.is_starting:
            self.all_saves.start()

            return

        self.saves.start()

    @property
    def is_starting(self) -> bool:
        is_closed = self.opened is NO_SAVE_OPEN and not self.is_busy

        return is_closed and bool(self.saves.saves)

    def show_parts(self, *, is_starting: bool, is_editing: bool) -> None:
        self.rows.Show(self.all_saves, is_starting)
        self.rows.Show(self.saves, not is_starting)
        self.rows.Show(self.editing, is_editing)
        self.rows.Layout()

    def _show_parts(self) -> None:
        is_closed = self.opened is NO_SAVE_OPEN and not self.is_busy
        self.show_parts(is_starting=self.is_starting, is_editing=not is_closed)

    def _go_to_area(self, step: int) -> None:
        if not self.is_busy:
            go_to_area(self.areas, step)

    def _redraw_after_resizing(self, event: wx.SizeEvent) -> None:
        event.Skip()
        self.resizing.StartOnce(RESIZING_ENDS_AFTER)

    def _return_to_window(self, event: wx.ActivateEvent) -> None:
        event.Skip()
        if event.GetActive() and not self.is_busy:
            self._refresh_list()

    def _take_step(self, form: Form, field: EditedField = A_STEP_OF_ITS_OWN) -> None:
        if form != self.form:
            self.history = with_step(self.history, self.form, field)
            self.form = form

    def _change_form(self, form: Form) -> None:
        self._take_step(form)
        self._show_form(form)

    def _show_form(self, form: Form) -> None:
        self.form = form
        with focus_kept(self.editing.start):
            self.editing.show_form(form)
            self._show_progress()

    def _notice(self) -> str:
        opened = self.opened
        if opened is NO_SAVE_OPEN or changes(self.form).count > 0:
            return ""

        path = opened.source.path
        if path != self.last_copy:
            return ""

        if path in self.in_the_game:
            return f'Saved as "{opened.source.title}". You can load it in the game.'

        return f"Saved as {path}."

    def _show_progress(self) -> None:
        count = changes(self.form).count
        self.saves.show_unsaved(count)
        title = f"* {self.plain_title}" if count > 0 else self.plain_title
        if self.GetTitle() != title:
            self.SetTitle(title)

        self.saves.Enable(not self.is_busy)
        self.editing.show_progress(
            self.form,
            self._notice(),
            is_busy=self.is_busy,
            steps=Steps(
                can_undo=can_undo(self.history, self.form),
                can_redo=can_redo(self.history),
            ),
        )

    def _start(self) -> None:
        self.focused = focused_window()
        self.is_busy = True
        self._show_parts()
        self._show_progress()

    def _finish(self) -> None:
        self.is_busy = False
        self._show_parts()
        self._show_progress()
        return_focus(self.focused, self._return_to_saves)

    def _fail(self, reason: str) -> None:
        self._finish()
        self._select_opened()
        wx.MessageBox(reason, TITLE, wx.OK | wx.ICON_ERROR, self)

    def _from_elsewhere(self) -> list[ListedSave]:
        files = [
            file
            for file in self.picked_files
            if file not in self.in_the_game and file.is_file()
        ]

        return list_campaign_saves(files)

    def _refresh_list(self) -> None:
        found = _find_saves(self.folder)
        self.in_the_game = frozenset(save.path for save in found.saves)
        saves = sorted(
            [
                *found.saves,
                *self._from_elsewhere(),
            ],
            key=lambda save: save.written_at,
            reverse=True,
        )
        self.all_saves.show(saves)
        self._show_saves(saves, found.reason)
        self._show_parts()

    def _show_saves(self, saves: list[ListedSave], reason: str) -> None:
        if not saves:
            self.saves.show_none(reason)

            return

        self.saves.show(saves)
        self._select_opened()

    def _ask_for_a_file(self) -> None:
        if self.is_busy:
            return

        with wx.FileDialog(
            self,
            "Open a save",
            defaultDir=str(self.folder),
            wildcard=FILE_KINDS,
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as dialog:
            if dialog.ShowModal() != wx.ID_OK:
                return

            file = Path(dialog.GetPath())

        self.open_file(file)

    def open_file(self, file: Path) -> None:
        found = _save_at(file)
        if not found.saves:
            self._fail(found.reason)

            return

        self._add_file(file)
        self._refresh_list()
        self._pick(found.saves[0])

    def _add_file(self, file: Path) -> None:
        self.picked_files = (
            *self.picked_files,
            file,
        )

    def _choose_folder(self) -> None:
        with wx.DirDialog(self, "Where are your saves?") as dialog:
            if dialog.ShowModal() != wx.ID_OK:
                return

            self.folder = Path(dialog.GetPath())

        self._refresh_list()

    def _once_settled(self, then: Callable[[], None]) -> None:
        count = changes(self.form).count
        if count == 0:
            then()

            return

        match ask_about_changes(self, TITLE, count):
            case "save":
                self._save(then)
            case "drop":
                then()
            case "stay":
                self._select_opened()

    def _pick(self, picked: ListedSave) -> None:
        opened = self.opened
        if opened is not NO_SAVE_OPEN and opened.source.path == picked.path:
            return

        self._once_settled(lambda: self._open_picked(picked))

    def _open_picked(self, picked: ListedSave) -> None:
        match picked:
            case UnreadableSave():
                self._fail(f"{picked.path.name} can't be read: {picked.reason}")
            case CampaignSave():
                self._open(picked)

    def _go_back(self) -> None:
        self._once_settled(self._close_save)

    def _close_save(self) -> None:
        opened = self.opened
        if opened is NO_SAVE_OPEN:
            return

        self.opened = NO_SAVE_OPEN
        self.form = Form(rows=())
        self.history = UndoHistory()
        self.editing.show_prompt("")
        self._show_parts()
        self._show_progress()
        self.all_saves.select(opened.source.path)
        self.all_saves.start()

    def _select_opened(self) -> None:
        if self.opened is not NO_SAVE_OPEN:
            self.saves.select(self.opened.source.path)

    def _open(self, picked: CampaignSave) -> None:
        self.opened = NO_SAVE_OPEN
        self.form = Form(rows=())
        self.saves.select(picked.path)
        self.editing.show_prompt(f"Opening {picked.title}...")
        self._start()
        run_in_background(lambda: open_save(picked), self._show_opened, self._fail)

    def _show_opened(self, opened: OpenSave) -> None:
        self.opened = opened
        self.form = _form_of(opened)
        self.history = UndoHistory()
        self.editing.show_save(self.form, opened.progress)
        self._select_opened()
        self._finish()

    def _edit(self, name: ResourceName, value: int) -> None:
        form = with_value(self.form, name, value)
        if form == self.form:
            return

        self._take_step(form, name)
        self.editing.show_notes(self.form)
        self._show_progress()

    def _enable(self, category: CategoryTitle) -> None:
        self._change_form(with_unfound_enabled(self.form, category))

    def _show_decks(self, form: Form, field: EditedField = A_STEP_OF_ITS_OWN) -> None:
        self._take_step(form, field)
        with focus_kept(self.editing.start):
            self.editing.show_form(form)
            self._show_progress()

    def _change_deck(self, wanted: WantedDeck) -> None:
        self._show_decks(with_deck(self.form, wanted))

    def _change_decks(self, wanted: tuple[WantedDeck, ...]) -> None:
        self._show_decks(with_decks(self.form, wanted))

    def _change_stats(self, wanted: WantedStats) -> None:
        shown = next(
            hero
            for hero in self.form.stats
            if hero.recorded.hero == wanted.recorded.hero
        )
        self._show_decks(with_stats(self.form, wanted), edited_stat(shown, wanted))

    def _change_gallery(self, wanted: WantedGallery) -> None:
        self._change_form(with_rooms(self.form, wanted, self.form.upgrades))

    def _change_upgrades(self, wanted: WantedUpgrades) -> None:
        self._change_form(with_rooms(self.form, self.form.gallery, wanted))

    def _change_wardrobe(self, wanted: WantedWardrobe) -> None:
        self._take_step(with_clothes(self.form, wanted))
        with focus_kept(self.editing.start):
            self.editing.show_form(self.form)
            self._show_progress()

    def _change_equipment(self, wanted: WantedEquipment) -> None:
        self._change_form(with_equipment(self.form, wanted))

    def _change_gear(self, wanted: WantedGear) -> None:
        self._change_form(with_gear(self.form, wanted))

    def _offer_unearned_collars(self, is_offered: bool) -> None:
        self._show_decks(
            with_unearned_collars_offered(self.form, is_offered=is_offered)
        )

    def _change_hand(self, wanted: WantedHand, field: EditedField) -> None:
        self._take_step(with_hand(self.form, wanted), field)
        with focus_kept(self.editing.start):
            self.editing.show_form(self.form)
            self._show_progress()

    def _offer_unfound_cards(self, is_offered: bool) -> None:
        self._show_decks(with_unfound_cards_offered(self.form, is_offered=is_offered))

    def _upgrade_every_deck(self) -> None:
        self._show_decks(with_every_deck_upgraded(self.form))

    def _shuffle(self) -> None:
        self._change_form(with_shuffled_contents(self.form))

    def _preview(self) -> None:
        with PreviewDialog(self, change_list(self.form)) as dialog:
            dialog.ShowModal()

    def _undo(self) -> None:
        if self.is_busy or not can_undo(self.history, self.form):
            return

        with focus_kept(self.editing.start):
            self.editing.undo.SetFocus()
            earlier = undone(self.history, self.form)
            self.history = earlier.history
            self._show_form(earlier.form)

    def _redo(self) -> None:
        if self.is_busy or not can_redo(self.history):
            return

        with focus_kept(self.editing.start):
            self.editing.redo.SetFocus()
            later = redone(self.history, self.form)
            self.history = later.history
            self._show_form(later.form)

    def _undo_all(self) -> None:
        if self.opened is not NO_SAVE_OPEN:
            self._change_form(_form_of(self.opened))

    def _save_changes(self) -> None:
        if changes(self.form).count > 0:
            self._save(self._open_copy)

    def _open_copy(self) -> None:
        for save in self.saves.saves:
            if save.path == self.last_copy:
                self._pick(save)

    def _save(self, when_saved: Callable[[], None]) -> None:
        opened = self.opened
        if opened is NO_SAVE_OPEN:
            return

        wanted = changes(self.form)
        self._start()
        run_in_background(
            lambda: write_modified_copy(opened.save, opened.source.path, wanted),
            lambda copy: self._show_written(copy, when_saved),
            self._fail,
        )

    def _show_written(self, copy: WrittenCopy, when_saved: Callable[[], None]) -> None:
        self.is_busy = False
        self.last_copy = copy.path
        self._add_file(copy.path)
        self._undo_all()
        self.history = UndoHistory()
        self._show_progress()
        return_focus(self.focused, self.saves.start)
        self._refresh_list()
        when_saved()

    def _leave(self) -> None:
        self.Destroy()

    def _close(self, event: wx.CloseEvent) -> None:
        if not event.CanVeto():
            self.Destroy()

            return

        event.Veto()
        if not self.is_busy:
            self._once_settled(self._leave)
