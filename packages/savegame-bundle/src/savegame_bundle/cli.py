import shutil
import sys
from pathlib import Path

import rich_click as click

from savegame_bundle.bundle_error import BundleError
from savegame_bundle.linux_folder import write_linux_folder
from savegame_bundle.program import PROGRAMS, Program
from savegame_bundle.windows_folder import write_windows_folder


def _remove_older_build(target: Path) -> None:
    if not target.exists():
        return

    older = target.with_name(f"{target.name}.older")
    try:
        target.rename(older)
    except PermissionError as error:
        raise BundleError(f"{target} is in use: close its program first") from error

    shutil.rmtree(older)


def _write_folder(program: Program, target: Path, cache: Path) -> None:
    if sys.platform == "win32":
        write_windows_folder(program, target, cache)

        return

    write_linux_folder(program, target)


@click.command(help="Put a program into a folder that runs without Python.")
@click.argument("program", type=click.Choice(tuple(PROGRAMS)))
@click.argument("target", type=click.Path(file_okay=False, path_type=Path))
@click.option(
    "--cache",
    type=click.Path(file_okay=False, path_type=Path),
    required=True,
    help="Folder that keeps the download of Python.",
)
def cli(program: str, target: Path, cache: Path) -> None:
    chosen = PROGRAMS[program]
    try:
        _remove_older_build(target)
        _write_folder(chosen, target, cache)
    except BundleError as error:
        raise click.ClickException(str(error)) from error
