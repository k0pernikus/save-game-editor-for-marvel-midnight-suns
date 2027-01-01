# Totally Legit Savegame Editor for Marvel's Midnight Suns

Gives you more credits, essences, intel, reagents, gifts, combat items and other resources, and lets you change your heroes' decks, stats and clothes, and the rooms and paintings of the Abbey. Your original save is never changed. This is an unofficial fan project.

[Web page](https://k0pernikus.github.io/save-game-editor-for-marvel-midnight-suns/) · [Nexus Mods](https://www.nexusmods.com/marvelsmidnightsuns/mods/463)

![The editor with a save open](https://k0pernikus.github.io/save-game-editor-for-marvel-midnight-suns/pictures/window.png)

## Windows

1. Download [`totally-legit-savegame-editor-gui-windows.zip`](https://github.com/k0pernikus/save-game-editor-for-marvel-midnight-suns/releases/latest), unpack it and start the `.exe` in the folder. It does not need administrator rights. If Windows warns about an unknown publisher, choose **More info**, then **Run anyway**.
1. Pick a save and change what you like, or press **Give me plenty of each**.
1. **Preview** lists what changes. **Undo** takes back the last step, **Undo all** everything since you opened the save.
1. Press **Save as new save**.
1. Load the new save in the game. A copy of `LETS_TRY` is called `LETS_TRY_modified_000`.

Greyed-out rows are things you have not found in the game yet. You can enable them, but adding a reagent early may affect quests that ask you to find it.

Under **Combat items** you change how many you own of each. Items you have equipped are not counted, the row shows them as `+1 equipped`. Items you enable do not come with their recipe.

![The combat items in the editor](https://k0pernikus.github.io/save-game-editor-for-marvel-midnight-suns/pictures/combat-items.png)

Under **Heroes** you swap, upgrade and modify the cards of a deck. The rules of the game apply: 8 cards, 1 to 4 of each type, at most 2 copies of a card and 1 Legendary. A card you replace goes to your collection. **Upgrade all** upgrades the deck and the spare cards of one hero, **Upgrade every deck** those of all heroes.

Under each card you read what it does, with its upgrade and modification, and how much Heroism it costs and gives. The Hunter's cards carry a mark: ☼ for Light, ☾ for Dark.

Below the deck are the level and the stats of the hero, and the friendship with the Hunter; for the Hunter, the balance of light and dark. A higher level raises Health and Offense, as in the game. Fill up the friendship points, and the hero levels up in the game with all the rewards.

Each hero can also get a combat bonus for the next mission, such as Well Rested.

![The deck and the stats of a hero](https://k0pernikus.github.io/save-game-editor-for-marvel-midnight-suns/pictures/heroes.png)

Further down you choose what the hero wears: suit, color, casual outfit and swimwear, for the Hunter also headgear. Picking something you do not have yet unlocks it.

Under **Clothes** you unlock clothes for every hero, also for those who have not joined yet, so you neither have to find them nor pay gloss for each one. Suits with a challenge come first, sorted by kind, then the clothes of each hero. Tick single pieces or whole groups, or pick what you want below the list and press **Unlock**. **Everything except challenges and quests** keeps those rewards locked, so you can still earn them yourself.

The Hunter also has **Base Appearance**: faces, skin, eyes, hair, beards, makeup and face sigils. The collars are listed under **Quests**. They have effects in combat. You can only put one on after the story has given you your first collar.

Suits of a DLC only work if your save has them.

![The clothes in the editor](https://k0pernikus.github.io/save-game-editor-for-marvel-midnight-suns/pictures/clothes.png)

Under **Paintings** you tick paintings you want to own and hang them in the rooms of the Abbey. **Fill empty frames** and **Shuffle all frames** pick paintings that fit the shape of the frame, for one room or for all of them.

![The paintings of a room](https://k0pernikus.github.io/save-game-editor-for-marvel-midnight-suns/pictures/paintings.png)

**Hunter's Quarters**, **Forge**, **War Room** and **Yard** list the upgrades of these rooms. In the Hunter's Quarters you also choose the colors of the bed and the curtains, and the paintings on your walls and tables.

![The Hunter's Quarters](https://k0pernikus.github.io/save-game-editor-for-marvel-midnight-suns/pictures/hunters-quarters.png)

## Keyboard

| Key | What it does |
|:---|:---|
| <kbd>Alt</kbd> + underlined letter | Presses that button or opens that tab. Windows shows the lines once you press <kbd>Alt</kbd>. |
| <kbd>Ctrl</kbd>+<kbd>Tab</kbd>, <kbd>Ctrl</kbd>+<kbd>1</kbd> to <kbd>9</kbd> and <kbd>0</kbd> | Next tab, or straight to one |
| <kbd>Ctrl</kbd>+<kbd>Page Down</kbd>, <kbd>Ctrl</kbd>+<kbd>Page Up</kbd> | Next or previous hero, in the same field |
| <kbd>Alt</kbd>+<kbd>H</kbd>, then the start of a name | Opens that hero |
| <kbd>Alt</kbd>+<kbd>T</kbd> | Jumps to the stats of the hero |
| <kbd>Ctrl</kbd>+<kbd>S</kbd>, <kbd>Ctrl</kbd>+<kbd>Z</kbd> | Saves as a new save, takes back the last step |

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
