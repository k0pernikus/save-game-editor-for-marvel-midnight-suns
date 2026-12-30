# Command line reference

Run the program from the folder it is in: `.\savegame-editor` in PowerShell, `./savegame-editor` on Linux. The examples leave that prefix out.

## Show a save

```powershell
savegame-editor show LETS_TRY
```

`LETS_TRY` is the name you gave the save in the game. Part of the name is enough if only one save matches. The path to a `.sav` file works too.

## Make an edited copy

```powershell
savegame-editor copy LETS_TRY MY_RUN credits=5000 intel=500
```

This copies `LETS_TRY` to a new save called `MY_RUN`. Names can use letters, digits, `_` and `-`.

The number is the new total, not an amount to add, so it can also lower a resource.

## More examples

Raise all essences:

```powershell
savegame-editor copy LETS_TRY ESSENCES attack-essence=1000 skill-essence=1000 heroic-essence=1000
```

Raise every reagent you have already found:

```powershell
savegame-editor copy LETS_TRY REAGENTS all-reagents=99
```

Set all reagents, but give one of them its own amount. Later values win:

```powershell
savegame-editor copy LETS_TRY MUSHROOMS all-reagents=50 oyster-mushroom=99
```

Get every gift:

```powershell
savegame-editor copy LETS_TRY GIFTS all-gifts=5
```

## Verify a save

```powershell
savegame-editor verify MY_RUN
```

The game stores two checksums in every save and rejects the save if they do not match. `verify` recalculates both, then checks that the save can be unpacked and its inventory read. It stops with an error if anything is wrong. `copy` runs the same checksum test on every save it writes.

## Resources you have not found yet

By default, only resources the save already knows can be changed. Something you found and used up counts as found, even at 0. Naming an unfound resource stops with an error, and `all-reagents` skips unfound reagents.

`--add-unfound` adds them anyway:

```powershell
savegame-editor copy LETS_TRY EVERYTHING all-reagents=99 --add-unfound
```

This may affect quests that ask you to find a reagent, such as everbloom.

Gifts can always be added. The hero comics belong to the Deadpool, Morbius, Storm and Venom DLCs, so leave out `all-gifts` if you do not own them.

## Names

| Kind | Names |
|:---|:---|
| Currencies | `credits`, `intel`, `gloss` |
| Essences | `attack-essence`, `skill-essence`, `heroic-essence` |
| Blueprints and keys | `blueprint`, `rare-blueprint`, `epic-blueprint`, `legendary-blueprint`, `arcane-key` |
| Mushrooms | `black-trumpet`, `chicken-mushroom`, `death-cap`, `dryads-saddle`, `oyster-mushroom` |
| Plants | `corpse-flower`, `doll-eyes`, `everbloom`, `moonflower`, `nightshade`, `spider-lily`, `witch-hazel`, `wolfsbane` |
| Numbered gifts | `gift-book01` to `21`, `gift-candles01` to `08`, `gift-comic01` to `12`, `gift-musicbox01` to `08`, `gift-snackbox01` to `08` |
| Abbey gifts | `gift-crystalball`, `gift-dagger`, `gift-goblet`, `gift-photoframe`, `gift-rootbeer`, `gift-skull`, `gift-tapercandle`, `gift-vase` |
| Hero comics | `gift-comic-deadpool`, `gift-comic-morbius`, `gift-comic-storm`, `gift-comic-venom` |
| Groups | `all-reagents`, `all-gifts` |
