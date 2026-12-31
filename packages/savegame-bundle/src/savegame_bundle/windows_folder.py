import hashlib
import os
import shutil
import sys
import urllib.request
import zipfile
from importlib.resources import files
from pathlib import Path

from savegame_bundle.app_folder import fill_app_folder, precompile
from savegame_bundle.bundle_error import BundleError
from savegame_bundle.needed_modules import library_folder, needed_modules
from savegame_bundle.program import Program

PYTHON = "3.15.3"
SHA256 = "7a81e95e5d28752c0a22b3eb6511738ce22749c78d58785bcd41678477b1be50"
ADDRESS = f"https://www.python.org/ftp/python/{PYTHON}/python-{PYTHON}-embed-amd64.zip"
SERIES = f"{sys.version_info.major}.{sys.version_info.minor}"
STEM = f"python{SERIES.replace('.', '')}"
BESIDE_THE_PROGRAM = (f"{STEM}.dll", "vcruntime140.dll")
LIBRARY = "lib"
APP = "app"


def _official_python(cache: Path) -> Path:
    if not PYTHON.startswith(f"{SERIES}."):
        raise BundleError(f"this is Python {SERIES}, the bundle is made for {PYTHON}")

    archive = cache / f"python-{PYTHON}-embed-amd64.zip"
    if not archive.is_file():
        cache.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(ADDRESS) as answer:
            archive.write_bytes(answer.read())

    found = (
        (hashlib)  # well-actually: multi-line
        .sha256(archive.read_bytes())
        .hexdigest()
    )
    if found != SHA256:
        raise BundleError(f"{archive} is not the official Python: {found}")

    return archive


def _name_in_library(file: Path, library: Path) -> str:
    compiled = file.with_suffix(".pyc")
    inside = compiled.relative_to(library)

    return inside.as_posix()


def _write_library(
    official: zipfile.ZipFile, needed: frozenset[Path], target: Path
) -> None:
    library = library_folder()
    wanted = {
        _name_in_library(file, library) for file in needed if file.suffix == ".py"
    }
    with (
        official.open(f"{STEM}.zip") as stored,
        zipfile.ZipFile(stored) as whole,
    ):
        missing = wanted - set(whole.namelist())
        if missing:
            raise BundleError(f"the official Python lacks {', '.join(sorted(missing))}")

        for name in sorted(wanted):
            whole.extract(name, target)


def _write_python(
    official: zipfile.ZipFile, needed: frozenset[Path], folder: Path
) -> None:
    modules = [file.name for file in needed if file.suffix == ".pyd"]
    library = folder / LIBRARY
    for name in BESIDE_THE_PROGRAM:
        official.extract(name, folder)

    for name in ("libffi-8.dll", *modules):
        official.extract(name, library)

    (library / "LICENSE-Python.txt").write_bytes(official.read("LICENSE.txt"))
    _write_library(official, needed, library)


def _write_cpp_runtime(official: zipfile.ZipFile, wx: Path) -> None:
    official.extract("vcruntime140_1.dll", wx)
    system = Path(os.environ["SYSTEMROOT"]) / "System32"
    shutil.copy2(system / "msvcp140.dll", wx)


def _write_starter(program: Program, official: zipfile.ZipFile, folder: Path) -> None:
    if program.has_window:
        starter = files("savegame_bundle") / "starters" / "sitecustomize.py"
        app = folder / LIBRARY / APP
        (app / "sitecustomize.py").write_bytes(starter.read_bytes())
        _write_cpp_runtime(official, app / "wx")
        (folder / f"{program.name}.exe").write_bytes(official.read("pythonw.exe"))

        return

    official.extract("python.exe", folder)
    (folder.parent / f"{program.name}.cmd").write_text(
        f'@"%~dp0{folder.name}\\python.exe" -m {program.package} %*\n',
        encoding="ascii",
        newline="\r\n",
    )


def _write_search_path(program: Program, folder: Path) -> None:
    lines = [
        LIBRARY,
        f"{LIBRARY}/{APP}",
    ]
    if program.has_window:
        lines.append("import site")

    (folder / f"{STEM}._pth").write_text("\n".join(lines), encoding="utf-8")


def write_windows_folder(program: Program, target: Path, cache: Path) -> None:
    root = target / program.name
    folder = root if program.has_window else root / "python"
    needed = needed_modules(program.package)
    app = folder / LIBRARY / APP
    app.mkdir(parents=True)
    fill_app_folder(app, needed.of_others)
    with zipfile.ZipFile(_official_python(cache)) as official:
        _write_python(official, needed.of_python, folder)
        _write_starter(program, official, folder)

    _write_search_path(program, folder)
    precompile(app)
