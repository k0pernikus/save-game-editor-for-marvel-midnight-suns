import compileall
import shutil
from collections.abc import Iterator
from importlib.util import find_spec
from pathlib import Path
from py_compile import PycInvalidationMode

from savegame_bundle.bundle_error import BundleError

ONLY_NEEDED_FILES = ("pygments", "wx")
WX_LIBRARIES = (
    "siplib",
    "wxbase34u_net",
    "wxbase34u_vc",
    "wxmsw34u_core",
    "libwx_baseu-",
    "libwx_baseu_net-",
    "libwx_gtk3u_core-",
)
WX_HELPERS = "wxpython.libs"
NOT_SHIPPED = shutil.ignore_patterns("__pycache__", "py.typed", "*.pyi")


def _package_folder(package: str) -> Path:
    spec = find_spec(package)
    if spec is None or not spec.submodule_search_locations:
        raise BundleError(f"the package {package} is not installed")

    return Path(spec.submodule_search_locations[0])


def _package_of(file: Path) -> str:
    folder = file.parent
    package = folder.name
    while (folder.parent / "__init__.py").is_file():
        folder = folder.parent
        package = folder.name

    return package


def _packages(files: frozenset[Path]) -> Iterator[str]:
    yield from sorted(
        {_package_of(file) for file in files if (file.parent / "__init__.py").is_file()}
    )


def _copy_needed_files(package: str, files: frozenset[Path], app: Path) -> None:
    source = _package_folder(package)
    libraries = {
        file for file in source.iterdir() if file.name.startswith(WX_LIBRARIES)
    }
    for file in files | libraries:
        if file.is_relative_to(source):
            target = app / file.relative_to(source.parent)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(file, target)

    helpers = source.parent / WX_HELPERS
    if package == "wx" and helpers.is_dir():
        shutil.copytree(helpers, app / WX_HELPERS)


def _copy_package(package: str, files: frozenset[Path], app: Path) -> None:
    if package in ONLY_NEEDED_FILES:
        _copy_needed_files(package, files, app)

        return

    shutil.copytree(_package_folder(package), app / package, ignore=NOT_SHIPPED)


def _write_version(window: Path) -> None:
    from savegame_window.version import source_version

    built = window / "version.txt"
    built.write_text(source_version(), encoding="utf-8")


def fill_app_folder(app: Path, files: frozenset[Path]) -> None:
    for package in _packages(files):
        _copy_package(package, files, app)

    window = app / "savegame_window"
    if window.is_dir():
        _write_version(window)


def _compiled(folder: Path, app: Path, *, is_readable: bool) -> None:
    is_done = compileall.compile_dir(
        folder,
        quiet=1,
        stripdir=app,
        legacy=not is_readable,
        invalidation_mode=PycInvalidationMode.UNCHECKED_HASH,
    )
    if not is_done:
        raise BundleError(f"{folder.name} could not be compiled")

    if is_readable:
        return

    for source in [file for file in folder.rglob("*") if file.suffix == ".py"]:
        source.unlink()


def precompile(app: Path) -> None:
    for folder in [entry for entry in app.iterdir() if entry.is_dir()]:
        _compiled(folder, app, is_readable=folder.name.startswith("savegame_"))
