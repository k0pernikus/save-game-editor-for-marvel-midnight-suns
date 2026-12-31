import shutil
import sys
from pathlib import Path

from savegame_bundle.app_folder import compile_other_packages, fill_app_folder
from savegame_bundle.needed_modules import library_folder, needed_modules
from savegame_bundle.program import Program

NOT_SHIPPED = ("_ctypes_test", "_test", "_tkinter", "xx")
STARTER = """#!/bin/sh
here="$(dirname "$(readlink --canonicalize "$0")")"
exec "$here/python/bin/{python}" -I -m {package} "$@"
"""


def _compiled_parts(library: Path) -> set[Path]:
    folder = library / "lib-dynload"

    return {file for file in folder.iterdir() if not file.name.startswith(NOT_SHIPPED)}


def write_linux_folder(program: Program, target: Path) -> None:
    root = target / program.name
    needed = needed_modules(program.package)
    base = Path(sys.base_prefix)
    library = root / "python" / library_folder().relative_to(base)
    python = f"python{sys.version_info.major}.{sys.version_info.minor}"
    for file in (
        base / "bin" / python,
        *needed.of_python,
        *_compiled_parts(library_folder()),
    ):
        copy = root / "python" / file.relative_to(base)
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(file, copy, follow_symlinks=True)

    app = library / "site-packages"
    app.mkdir(parents=True)
    fill_app_folder(app, needed.of_others)
    compile_other_packages(app)
    starter = root / program.name
    starter.write_text(
        STARTER.format(python=python, package=program.package), encoding="utf-8"
    )
    starter.chmod(0o755)
