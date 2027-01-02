# Totally Legit Savegame Editor for Marvel's Midnight Suns

Change your credits, essences, reagents, gifts and combat items, your heroes' decks, stats and clothes, the rooms and paintings of the Abbey, and the cards of a battle. Your original save is never changed. This is an unofficial fan project.

[Web page](https://k0pernikus.github.io/save-game-editor-for-marvel-midnight-suns/) · [Nexus Mods](https://www.nexusmods.com/marvelsmidnightsuns/mods/463)

![The editor with a save open](https://k0pernikus.github.io/save-game-editor-for-marvel-midnight-suns/pictures/window.png)

## Windows

1. Download [`totally-legit-savegame-editor-gui-windows.zip`](https://github.com/k0pernikus/save-game-editor-for-marvel-midnight-suns/releases/latest), unpack it and start the `.exe` in the folder. It does not need administrator rights. If Windows warns about an unknown publisher, choose **More info**, then **Run anyway**.
1. Open a save from the list, or one from anywhere on your computer with **Open file...**. Then pick a page on the left and change what you like. **Back to all saves** closes it again.
1. **Preview** lists what changes. **Undo** takes back the last step, **Undo all** everything since you opened the save.
1. Press **Save as new save**. As long as **UNSAVED** is shown at the top, there is something to save.
1. Load the new save in the game. A copy of `LETS_TRY` is called `LETS_TRY_modified_000`. It is in the same folder as the original.

### Quick actions

Tick what you want and press **Do all ticked**, or use the button of a single row. Challenge and quest rewards, levels, missing cards and collars are left out unless you tick them.

### Combat

**Battle** needs a save made during a mission. Move cards between your hand, the draw pile, the played or discarded and the exhausted cards, with the mouse or the keyboard. Add special cards, pick the heroes of a combo, and change Heroism, card plays, moves, redraws, health, block and the equipped items. This only affects the current mission.

![The cards of a battle](https://k0pernikus.github.io/save-game-editor-for-marvel-midnight-suns/pictures/battle.png)

**Combat items** sets how many you own of each. Items you have equipped are not counted, the row shows them as `+1 equipped`. Items you enable do not come with their recipe.

### Inventory

**Resources**, **Reagents**, **Gifts** and **Containers**. Greyed-out rows are things you have not found in the game yet. You can enable them, but adding a reagent early may affect quests that ask you to find it.

Gamma coils, intel caches and artifacts get random contents that match your heroes and unlocked regions. **Shuffle contents** rerolls the unopened ones.

### Heroes

**Decks and stats** is where you swap, upgrade and modify the cards of a deck. The rules of the game apply: 8 cards, 1 to 4 of each type, at most 2 copies of a card and 1 Legendary. A card you replace goes to your collection. Cards marked ☼ are Light, those marked ☾ are Dark.

On the same page you change level, stats, friendship, combat bonus and clothes, and the Hunter's balance, collar and passive. A higher level raises Health and Offense, as in the game. Fill up the friendship points, and the hero levels up in the game with all the rewards. Clothes you pick but do not have yet get unlocked. Collars you have not earned are only offered if you tick the box for it.

![The deck, the collar and the stats of the Hunter](https://k0pernikus.github.io/save-game-editor-for-marvel-midnight-suns/pictures/heroes.png)

**Card inventory** lists every card with its effect and how many you own. Tick a card to get it.

![The card inventory](https://k0pernikus.github.io/save-game-editor-for-marvel-midnight-suns/pictures/card-inventory.png)

### Abbey upgrades

**Forge**, **War Room** and **Yard** list the upgrades of these rooms, the Forge also the research.

### Cosmetics

**Clothes** unlocks clothes for the heroes you have recruited, without finding them or paying gloss. Tick single pieces or whole groups, or pick what you want below the list and press **Unlock**. **Everything except challenges and quests** keeps those rewards locked, so you can still earn them yourself. The Hunter also has **Base Appearance**: faces, skin, eyes, hair, beards, makeup and face sigils.

Suits of a DLC only work if your save has them.

![The clothes](https://k0pernikus.github.io/save-game-editor-for-marvel-midnight-suns/pictures/clothes.png)

**Hunter's Quarters** has the furniture, the colors of the bed and the curtains, and the paintings of your room. **Paintings in other rooms** fills the frames of the Abbey, **Painting collection** sets which paintings you own. **Fill empty frames** and **Shuffle all frames** pick paintings that fit the shape of the frame.

![The Hunter's Quarters](https://k0pernikus.github.io/save-game-editor-for-marvel-midnight-suns/pictures/hunters-quarters.png)

## Keyboard

| Key | What it does |
|:---|:---|
| <kbd>Alt</kbd> + underlined letter | Presses that button or goes to that field. Windows shows the lines once you press <kbd>Alt</kbd>. |
| <kbd>F6</kbd>, <kbd>Shift</kbd>+<kbd>F6</kbd> | Moves between the saves, the list of pages, the page and the buttons below |
| <kbd>Ctrl</kbd>+<kbd>Tab</kbd>, <kbd>Ctrl</kbd>+<kbd>1</kbd> to <kbd>9</kbd> and <kbd>0</kbd> | Next page, or straight to one of the first ten |
| <kbd>Ctrl</kbd>+<kbd>Page Down</kbd>, <kbd>Ctrl</kbd>+<kbd>Page Up</kbd> | Next or previous hero or room |
| <kbd>Ctrl</kbd>+<kbd>F</kbd> | Searches cards or clothes |
| <kbd>Ctrl</kbd>+<kbd>O</kbd> | Opens a save from anywhere on your computer |
| <kbd>Ctrl</kbd>+<kbd>W</kbd> | Goes back to the list of all saves |
| <kbd>Ctrl</kbd>+<kbd>↑</kbd>, <kbd>Ctrl</kbd>+<kbd>↓</kbd>, <kbd>Del</kbd>, <kbd>Shift</kbd>+<kbd>Del</kbd> | In a battle: moves the picked cards to your hand, to the draw pile, to the discarded or to the exhausted cards |
| <kbd>Ctrl</kbd>+<kbd>S</kbd>, <kbd>Ctrl</kbd>+<kbd>Z</kbd>, <kbd>Ctrl</kbd>+<kbd>Y</kbd> | Saves as a new save, undoes the last step, redoes it |

## Linux and Steam Deck

Download [`totally-legit-savegame-editor-gui-linux.tar.xz`](https://github.com/k0pernikus/save-game-editor-for-marvel-midnight-suns/releases/latest), unpack it and start the program in the folder. This build is untested. It looks for the saves of Proton by itself and needs Ubuntu 24.04 or a system of similar age.

## Command line

Download [`totally-legit-savegame-editor-cli-windows.zip` or `totally-legit-savegame-editor-cli-linux.tar.xz`](https://github.com/k0pernikus/save-game-editor-for-marvel-midnight-suns/releases/latest), unpack it and open a terminal in the folder.

```powershell
.\savegame-editor show LETS_TRY
.\savegame-editor copy LETS_TRY credits=5000 intel=500
```

The copy is called `LETS_TRY_modified_000`, the next one `LETS_TRY_modified_001`.

All commands and names are in the [command line reference](docs/command-line.md).

## Is this download genuine?

Check it with the [GitHub CLI](https://cli.github.com/), after signing in once with `gh auth login`:

```powershell
gh attestation verify totally-legit-savegame-editor-gui-windows.zip --repo k0pernikus/save-game-editor-for-marvel-midnight-suns
```

If this fails, the file was not built here or was changed. Do not run it.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Credits

This tool was created with the help of [Anthropic's Claude](https://claude.ai).

## License

[MIT](LICENSE)

## Legal

*Marvel's Midnight Suns* and all names in it belong to their respective owners, who neither made nor endorse this editor. They are mentioned only to say which game it works with and what is in its saves.
