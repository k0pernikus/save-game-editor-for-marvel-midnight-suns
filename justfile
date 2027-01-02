set shell := ["sh", "-cu"]
set windows-shell := ["sh", "-cu"]
set positional-arguments

ci:
    hk check --all

fix:
    hk fix --all

test-unit:
    mise run test-unit

test-speed:
    mise run test-speed

build:
    mise run build

window:
    uv run --python 3.15 --project "{{justfile_directory()}}" savegame-window

preview-page:
    mise run preview-page

show save:
    uv run --python 3.15 --project "{{justfile_directory()}}" savegame-editor show "$@"

verify save:
    uv run --python 3.15 --project "{{justfile_directory()}}" savegame-editor verify "$@"

copy save +assignments:
    uv run --python 3.15 --project "{{justfile_directory()}}" savegame-editor copy "$@"

hooks:
    hk install

prepare-development-environment:
    mise install
    mise exec -- uv sync --python 3.15 --project "{{justfile_directory()}}"
    mise exec -- hk install
