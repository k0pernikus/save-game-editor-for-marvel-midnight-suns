from collections import Counter
from collections.abc import Callable, Mapping
from cProfile import Profile

NATIVE = "<built-in method "


def _counted(run: Callable[[], object]) -> Profile:
    profile = Profile()
    profile.runcall(run)

    return profile


def calls_in(run: Callable[[], object]) -> int:
    return sum(entry.callcount for entry in _counted(run).getstats())


def window_calls_in(run: Callable[[], object]) -> Mapping[str, int]:
    calls: Counter[str] = Counter()
    for entry in _counted(run).getstats():
        name = str(entry.code)
        method = name.removeprefix(NATIVE)
        if name != method and method[0].isupper():
            calls[method.removesuffix(">")] += entry.callcount

    return calls
