from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Program:
    name: str
    package: str
    has_window: bool
    starter: str
    python: str


PROGRAMS = {
    "window": Program(
        name="Totally Legit Savegame Editor for Marvel's Midnight Suns",
        package="savegame_window",
        has_window=True,
        starter="window",
        python="pythonw.exe",
    ),
    "command": Program(
        name="savegame-editor",
        package="savegame_editor",
        has_window=False,
        starter="command",
        python="python.exe",
    ),
}
