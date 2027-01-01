from collections.abc import Generator
from contextlib import contextmanager

import rich_click as click

from savegame_editor.combat_items.owned_items import item_amounts
from savegame_editor.containers.container_totals import container_totals
from savegame_editor.edited_copy.modified_copy import write_modified_copy
from savegame_editor.edited_copy.wanted_changes import ContainerContents, WantedChanges
from savegame_editor.foundation.editor_error import EditorError
from savegame_editor.inventory.amounts import (
    current_amounts,
)
from savegame_editor.inventory.object_table import (
    read_objects,
)
from savegame_editor.resources.assignments import (
    Assignment,
    editable_resources,
    expand_assignments,
    found_resources,
    parse_assignment,
)
from savegame_editor.resources.catalogue import (
    COMBAT_ITEMS,
    CONTAINERS,
    REAGENTS,
    RESOURCES,
)
from savegame_editor.resources.resource import ResourceName
from savegame_editor.save_file.checksum import read_checksums
from savegame_editor.save_file.save_codec import (
    decode_save,
)
from savegame_editor.save_folder.game_folder import find_save


@contextmanager
def _errors_for_the_command_line() -> Generator[None]:
    try:
        yield
    except EditorError as error:
        raise click.ClickException(str(error)) from error


def _print_amounts(history: bytes) -> None:
    amounts = current_amounts(history)
    items = item_amounts(history)
    totals = container_totals(history)
    shown = {
        **{
            resource.name: amounts[resource.asset].value
            for resource in RESOURCES
            if resource.asset in amounts
        },
        **{
            item.name: items.stored.get(item.asset, 0)
            for item in COMBAT_ITEMS.resources
            if item.asset in items.found
        },
        **{
            container.name: totals[container.asset]
            for container in CONTAINERS.resources
            if container.asset in totals
        },
    }
    width = max(len(name) for name in shown)
    for name, amount in shown.items():
        click.echo(f"{name:{width}}{amount:>8}")


def _print_checksums(content: bytes) -> None:
    for checksum in read_checksums(content):
        click.echo(
            f"{checksum.part} checksum: stored {checksum.stored:08x}, "
            f"computed {checksum.computed:08x}"
        )


def _print_skipped(
    assignments: list[Assignment], editable: frozenset[ResourceName]
) -> None:
    targets = {assignment.target for assignment in assignments}
    skipped = [
        resource.name
        for category in (REAGENTS, COMBAT_ITEMS)
        if category in targets
        for resource in category.resources
        if resource.name not in editable
    ]
    if skipped:
        click.echo(f"skipped, not found yet: {', '.join(skipped)}", err=True)


@click.group(
    help="Totally Legit Savegame Editor for Marvel's Midnight Suns. Shows, copies and verifies saves."
)
def cli() -> None:
    pass


@cli.command(help="Print the resources of a save.")
@click.argument("save")
def show(save: str) -> None:
    with _errors_for_the_command_line():
        _print_amounts(decode_save(find_save(save).read_bytes()).history)


@cli.command(help="Check a save's checksums and that its inventory can be read.")
@click.argument("save")
def verify(save: str) -> None:
    with _errors_for_the_command_line():
        path = find_save(save)
        content = path.read_bytes()
        click.echo(path)
        _print_checksums(content)
        history = decode_save(content).history
        click.echo(f"game objects: {len(read_objects(history))}")
        click.echo(f"inventory entries: {len(current_amounts(history))}")


@cli.command(help="Write an edited copy of a save as a new save.")
@click.argument("save")
@click.argument("assignments", nargs=-1)
@click.option(
    "--add-unfound",
    is_flag=True,
    help="Also add resources this save has not found yet. Gifts never need this.",
)
@click.option(
    "--shuffle-contents",
    "contents",
    flag_value="shuffled",
    default="kept",
    type=click.Choice(
        [
            "kept",
            "shuffled",
        ]
    ),
    help="Roll new contents for all gamma coils, intel caches and artifacts.",
)
def copy(
    save: str,
    assignments: tuple[str, ...],
    contents: ContainerContents,
    *,
    add_unfound: bool,
) -> None:
    with _errors_for_the_command_line():
        parsed = [parse_assignment(text) for text in assignments]
        source = find_save(save)
        original = decode_save(source.read_bytes())
        found = found_resources(
            current_amounts(original.history).keys()
            | item_amounts(original.history).found
        )
        editable = editable_resources(found, add_unfound=add_unfound)
        wanted = WantedChanges(
            amounts=expand_assignments(parsed, editable),
            contents=contents,
            decks=(),
            stats=(),
        )
        _print_skipped(parsed, editable)
        if wanted.count == 0:
            raise click.UsageError("nothing to change in this save")

        written = write_modified_copy(original, source, wanted)
        content = written.path.read_bytes()
        click.echo(f"saved as: {written.title}")
        click.echo(f"written: {written.path}")
        _print_checksums(content)
        _print_amounts(decode_save(content).history)
