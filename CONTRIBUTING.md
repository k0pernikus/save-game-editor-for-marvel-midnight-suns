# Contributing

Needs [mise](https://mise.jdx.dev/). Trust the folder once with `mise trust`, then:

| Command | What it does |
|:---|:---|
| `just prepare-development-environment` | Installs the tools and the git hooks |
| `just ci` | Runs every check: ruff, ty, well-actually, ast-grep, typos and the tests |
| `just fix` | Formats the code |
| `mise run picture` | Draws the picture of the README into `build/picture/`, on Windows. |
| `just window` | Starts the graphical editor from the source |
| `just build` | Builds both programs for your system into `dist/`, in place of older builds |

To run the command line program from the source, put `uv run --python 3.15` in front of `savegame-editor`.

## README picture

A GitHub Action draws it for every release and publishes it on the `pictures` branch. To refresh it in between, run `gh workflow run picture`.

## Release

The title of the editor shows the version tag it was built from, or the short commit if there is none. Push a version tag to release. GitHub then runs every check, builds the four programs, attests them and publishes the release. Attestations need a public repository, so in a private one the run fails before anything is published.

```powershell
git tag v1.0.0
git push origin v1.0.0
```
