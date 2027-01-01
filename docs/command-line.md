# Command line reference

Run the program from the folder it is in: `.\savegame-editor` in PowerShell, `./savegame-editor` on Linux. The examples leave that prefix out.

## Show a save

```powershell
savegame-editor show LETS_TRY
```

`LETS_TRY` is the name you gave the save in the game. Part of the name is enough if only one save matches. The path to a `.sav` file works too.

## Make an edited copy

```powershell
savegame-editor copy LETS_TRY credits=5000 intel=500
```

This writes a new save called `LETS_TRY_modified_000`. The next copy is `LETS_TRY_modified_001`, whether you copy the original or `LETS_TRY_modified_000`.

The number is the new total, not an amount to add, so it can also lower a resource.

## More examples

Raise all essences:

```powershell
savegame-editor copy LETS_TRY attack-essence=1000 skill-essence=1000 heroic-essence=1000
```

Raise every reagent you have already found:

```powershell
savegame-editor copy LETS_TRY all-reagents=99
```

Set all reagents, but give one of them its own amount. Later values win:

```powershell
savegame-editor copy LETS_TRY all-reagents=50 oyster-mushroom=99
```

Get every gift:

```powershell
savegame-editor copy LETS_TRY all-gifts=5
```

Get every painting, one of each:

```powershell
savegame-editor copy LETS_TRY all-paintings=1
```

Get 5 of every combat item you have owned before:

```powershell
savegame-editor copy LETS_TRY all-combat-items=5
```

Roll new contents for the gamma coils, intel caches and artifacts you own:

```powershell
savegame-editor copy LETS_TRY --shuffle-contents
```

## Verify a save

```powershell
savegame-editor verify LETS_TRY_modified_000
```

The game stores two checksums in every save and rejects the save if they do not match. `verify` recalculates both, then checks that the save can be unpacked and its inventory read. It stops with an error if anything is wrong. `copy` runs the same checksum test on every save it writes.

## Resources you have not found yet

By default, only resources the save already knows can be changed. Something you found and used up counts as found, even at 0. Naming an unfound resource stops with an error, and `all-reagents` and `all-combat-items` skip unfound ones. A combat item counts as found once you have owned it.

`--add-unfound` adds them anyway:

```powershell
savegame-editor copy LETS_TRY all-reagents=99 --add-unfound
```

This may affect quests that ask you to find a reagent, such as everbloom.

Combat items added this way do not come with their recipe. Leave out `dread-mark` (Morbius), `effort-maximizer` (Deadpool) and `symbiote-bomb` (Venom) if you do not own the DLC.

Gifts and paintings can always be added. A painting on a wall counts as 0 until you take it down. Hanging paintings, rooms and clothes are only in the editor with a window.

The DLC comics belong to the Deadpool, Morbius, Storm and Venom DLCs, so leave out `all-gifts` if you do not own them.

## Names

| Kind | Names |
|:---|:---|
| Currencies | `credits`, `intel`, `gloss`, `compliments` |
| Essences | `attack-essence`, `skill-essence`, `heroic-essence` |
| Blueprints and keys | `blueprint`, `rare-blueprint`, `epic-blueprint`, `legendary-blueprint`, `arcane-key` |
| Mushrooms | `black-trumpet`, `chicken-mushroom`, `death-cap`, `dryads-saddle`, `oyster-mushroom` |
| Plants | `corpse-flower`, `doll-eyes`, `everbloom`, `moonflower`, `nightshade`, `spider-lily`, `witch-hazel`, `wolfsbane` |
| Numbered gifts | `gift-book01` to `21`, `gift-candles01` to `08`, `gift-comic01` to `12`, `gift-musicbox01` to `08`, `gift-snackbox01` to `08` |
| Abbey gifts | `gift-crystalball`, `gift-dagger`, `gift-goblet`, `gift-photoframe`, `gift-rootbeer`, `gift-skull`, `gift-tapercandle`, `gift-vase` |
| DLC comics | `gift-comic-deadpool`, `gift-comic-morbius`, `gift-comic-storm`, `gift-comic-venom` |
| Common combat items | `agility-serum`, `battlefield-scanner`, `charm-of-clarity`, `focusing-lens`, `healing-salve`, `mercury-totem`, `nanotech-weave`, `recovery-nanobot`, `strength-tonic` |
| Rare combat items | `anti-material-charm`, `armor-piercing-charm`, `blessed-blade`, `focusing-beacon`, `fury-totem`, `greater-healing-salve`, `greater-strength-tonic`, `ironoak-charm`, `nanite-edge`, `rune-of-aggression`, `targeting-module`, `vampiric-essence` |
| Epic combat items | `battlefield-scanner-mk-ii`, `dread-mark`, `greater-charm-of-clarity`, `major-strength-tonic`, `neural-enhancer`, `obsidian-athame`, `rune-of-invigoration`, `rune-of-vertigo`, `symbiote-bomb`, `utility-belt`, `vial-of-shadows` |
| Legendary combat items | `blessed-relic`, `channeling-hex`, `creed-repellent`, `cursed-effigy`, `effort-maximizer`, `gamma-agitator`, `gamma-reversion-pulse`, `habanero-dart`, `overdrive-serum`, `phoenix-flame`, `reality-anchor`, `revitalizing-swarm`, `symbiote-muffler`, `zinger-protocol` |
| Paintings | `allegory-of-the-transience-of-life`, `a-cottage-in-the-woods`, `the-curious-little-girl`, `the-damsel-and-orlando`, `the-death-of-harmonia`, `the-devil-and-tom-walker`, `the-dream-of-aeneas`, `evening-in-the-woods`, `the-farrier`, `the-flower-girl`, `a-forest-at-dawn-with-a-deer-hunt`, `girl-with-cherries`, `the-glorification-of-the-royal-hungarian-saints`, `hearts-ease`, `lachrymae`, `magician-and-dragon`, `moonlight-on-mount-lafayette`, `noah-the-eve-of-the-deluge`, `portrait-of-susanna-rose`, `retreat-from-the-storm`, `the-return-of-the-cattle`, `ruin-by-the-sea`, `schloss-milkel-in-moonlight`, `the-silver-tureen`, `still-life-with-a-skull-and-a-writing-quill`, `two-men-contemplating-the-moon`, `wanderer-in-the-storm`, `the-magic-circle`, `moonlight-wood-island-light`, `the-race-track`, `sleep`, `the-weeders`, `the-ferryman`, `mercys-dream`, `saint-anthony-tormented-by-demons`, `the-serenade`, `the-titans-goblet`, `demon-in-chains`, `vanitas-still-life` |
| Containers | `gamma-coil`, `intel-cache`, `artifact`, each also as `rare-`, `epic-` and `legendary-` |
| Groups | `all-reagents`, `all-gifts`, `all-paintings`, `all-combat-items` |
