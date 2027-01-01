from collections.abc import Callable, Collection

import wx

from savegame_editor.containers.kits import HeroName
from savegame_editor.containers.roster import HERO_LABELS
from savegame_window.window.side_list import SideList

ABOUT_THE_LIST = (
    "Type a name to jump to a hero. Ctrl+Page Down and Ctrl+Page Up show the next"
    " and the previous hero."
)


class HeroList(SideList):
    def __init__(
        self,
        parent: wx.Window,
        when_picked: Callable[
            [
                HeroName,
            ],
            None,
        ],
    ) -> None:
        super().__init__(
            parent, "Heroes", lambda number: when_picked(self.heroes[number])
        )
        self.heroes: list[HeroName] = []
        self.SetToolTip(ABOUT_THE_LIST)

    def show_heroes(self, available: Collection[HeroName], hero: HeroName) -> None:
        self.heroes = [known for known in HERO_LABELS if known in available]
        self.show(
            [HERO_LABELS[known] for known in self.heroes], self.heroes.index(hero)
        )

    def after(self, hero: HeroName, step: int) -> HeroName:
        return self.heroes[(self.heroes.index(hero) + step) % len(self.heroes)]
