import subprocess
from importlib.resources import files
from pathlib import Path

FOLDER = Path(__file__).parent
COMMIT = [
    "git",
    "describe",
    "--always",
    "--exclude=*",
    "--dirty=-modified",
]
RELEASE = [
    "git",
    "describe",
    "--tags",
    "--exact-match",
    "--match=v*",
    "--dirty=-modified",
]


def source_version() -> str:
    release = subprocess.run(
        RELEASE, cwd=FOLDER, capture_output=True, text=True, check=False
    )
    if release.returncode == 0:
        return release.stdout.strip()

    commit = subprocess.run(
        COMMIT, cwd=FOLDER, capture_output=True, text=True, check=True
    )

    return commit.stdout.strip()


def running_version() -> str:
    built = files("savegame_window") / "version.txt"
    if built.is_file():
        return built.read_text(encoding="utf-8")

    return source_version()
