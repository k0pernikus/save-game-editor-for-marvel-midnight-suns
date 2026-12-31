import shutil
import sys
from pathlib import Path

import rich_click as click

from savegame_bundle.bundle_error import BundleError
from savegame_bundle.linux_folder import write_linux_folder
from savegame_bundle.program import PROGRAMS
from savegame_bundle.windows_folder import write_windows_folder
from savegame_window.version import source_version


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
    if target.exists():
        shutil.rmtree(target)

    try:
        if sys.platform == "win32":
            write_windows_folder(chosen, target, cache, source_version())
        else:
            write_linux_folder(chosen, target, source_version())
    except BundleError as error:
        raise click.ClickException(str(error)) from error
