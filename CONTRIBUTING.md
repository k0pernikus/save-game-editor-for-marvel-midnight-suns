# Contributing

Needs [mise](https://mise.jdx.dev/). Trust the folder once with `mise trust`, then:

| Command | What it does |
|:---|:---|
| `just prepare-development-environment` | Installs the tools and the git hooks |
| `just ci` | Runs every check: ruff, ty, well-actually, ast-grep, typos and the tests |
| `just fix` | Formats the code |
| `just test-speed` | Tests that the window stays fast, on Windows |
| `mise run pictures` | Draws the pictures of the editor for the web page into `site/public/pictures/`, on Windows. |
| `just preview-page` | Draws the pictures and shows the web page in the browser as it is on your computer, on Windows. <kbd>Ctrl</kbd>+<kbd>C</kbd> ends it. |
| `just window` | Starts the graphical editor from the source |
| `just build` | Builds both programs for your system into `dist/`, in place of older builds |

To run the command line program from the source, put `uv run --python 3.15` in front of `savegame-editor`.

## Platforms

The editor is made for Windows, and changes are tried out there. The Linux build is provided untested: GitHub builds it and checks that its window opens, nothing more. A change does not need a test on Linux.

## Speed

A save should open within a second and a page within a tenth of one. Timings differ too much between computers to test them, so the tests count instead how often a save is read, and how many controls are made, moved or locked. They are in the `tests/speed` folders. `just ci` runs the one for reading, `just test-speed` the ones for the window, and GitHub runs them all.

If a change needs more of these for a good reason, raise the limit in the test.

## Pictures

The `page` workflow draws the pictures of the editor, with made-up saves, from the commit it publishes. They are part of the web page, and the README and the description on Nexus Mods show them from there. Nobody takes screenshots by hand. They follow the order of the pages: Quick actions (`window.png`), the list of saves, Battle, Combat items, Resources, Containers, Decks and stats, Card inventory, Clothes, Hunter's Quarters, Paintings in other rooms, then the preview, which is drawn over the editor. Each picture is as tall as its own content.

## Web page

The [web page](https://k0pernikus.github.io/save-game-editor-for-marvel-midnight-suns/) lives in `site/` with its own tools and is not part of the programs. GitHub alone publishes it: when `site/` changes on `main`, and after each release, so its downloads are always the latest ones. Use `docs:` for its commits.

In `site/`, after `mise trust` and `mise install`:

| Command | What it does |
|:---|:---|
| `mise run preview` | Shows the page without drawing its pictures again |
| `mise run check` | Checks format, style and types |
| `mise run build` | Builds the page into `site/dist/` |

## Nexus Mods

GitHub maintains the [page on Nexus Mods](https://www.nexusmods.com/marvelsmidnightsuns/mods/463). Changes made on Nexus itself get overwritten.

| What | Where it comes from |
|:---|:---|
| Summary and description | `nexus/`, sent whenever it changes on `main` |
| Files | Each release, through the `nexus` workflow |
| Tags | `nexus/tags.txt`. Nexus only lets you change them on its site, so the `nexus page` workflow compares them and fails if they differ. |

If an upload fails, open its run on GitHub and choose **Re-run failed jobs**, so files that made it are not uploaded twice. The **Images** tab and the permissions are only on Nexus.

The [API key](https://www.nexusmods.com/settings/api-keys) is the secret `NEXUSMODS_API_KEY` of the GitHub environment `nexus`, which only `main` can use. Never give the key to a step that does not need it, and pin every action in a job that has it to a commit.

## Versions

Versions follow [Semantic Versioning](https://semver.org/) from the player's point of view. [Commitizen](https://commitizen-tools.github.io/commitizen/) works out the next one from the commit messages since the last release:

| Commit | Next version | Use it for |
|:---|:---|:---|
| `fix:`, `perf:`, `refactor:` | 1.0.**1** | Something works that did not before |
| `feat:` | 1.**1**.0 | The editor can do something new |
| `feat!:` or `BREAKING CHANGE:` in the message | **2**.0.0 | Commands or resource names of the command line change, or saves that used to work no longer do |
| `docs:`, `test:`, `ci:`, `chore:` | no release | Nothing a player notices |

A commit hook rejects messages in any other form. The tag of a release is the only place that holds the version, so there is no number to raise in a file. The title of the editor shows it, or the short commit in a build that is not a release.

## Release

Releases are built and published by GitHub alone. Builds on your own computer are for development.

```powershell
gh workflow run release
```

The workflow works out the version, runs every check, builds the four programs, attests them, publishes them with a list of changes, and hands them to Nexus Mods. The tag comes last, so a run that fails leaves nothing behind. It stops if there is nothing new to release. Attestations need a public repository.
