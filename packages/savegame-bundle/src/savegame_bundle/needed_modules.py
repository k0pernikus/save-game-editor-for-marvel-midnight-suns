import sys
from dataclasses import dataclass
from importlib.util import find_spec
from modulefinder import ModuleFinder
from pathlib import Path
from sysconfig import get_path

from savegame_bundle.bundle_error import BundleError

NEVER_USED = (
    "_aix_support",
    "_bz2",
    "_hashlib",
    "_ios_support",
    "_lzma",
    "_osx_support",
    "_pydatetime",
    "_pydecimal",
    "_pyrepl",
    "_ssl",
    "_wmi",
    "_zstd",
    "asyncio",
    "doctest",
    "ftplib",
    "multiprocessing",
    "pdb",
    "pydoc",
    "pydoc_data",
    "rlcompleter",
    "ssl",
    "tarfile",
    "tkinter",
    "unittest",
    "webbrowser",
    "wx.adv",
    "wx.html",
    "xml",
    "xmlrpc",
)


@dataclass(frozen=True, slots=True)
class NeededModules:
    of_python: frozenset[Path]
    of_others: frozenset[Path]


def _starter(package: str) -> Path:
    spec = find_spec(f"{package}.__main__")
    if spec is None or spec.origin is None:
        raise BundleError(f"{package} cannot be started")

    return Path(spec.origin)


def library_folder() -> Path:
    return Path(get_path("stdlib"))


def _whole_packages(files: set[Path], library: Path) -> set[Path]:
    packages = {
        file.parent for file in files if (file.parent / "__init__.py").is_file()
    } - {
        library,
    }

    return {
        module
        for package in packages
        for module in package.iterdir()
        if module.suffix == ".py"
    }


def needed_modules(package: str) -> NeededModules:
    finder = ModuleFinder(sys.path, excludes=NEVER_USED)
    finder.run_script(str(_starter(package)))
    finder.import_hook("encodings")
    sources = [vars(module)["__file__"] for module in finder.modules.values()]
    used = {Path(source) for source in sources if source}
    library = library_folder()
    others = library / "site-packages"
    of_python = {
        file
        for file in used
        if file.is_relative_to(sys.base_prefix) and not file.is_relative_to(others)
    }

    return NeededModules(
        of_python=frozenset(of_python | _whole_packages(of_python, library)),
        of_others=frozenset(used - of_python),
    )
