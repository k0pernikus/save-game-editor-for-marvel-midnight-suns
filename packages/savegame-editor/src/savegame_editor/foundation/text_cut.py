from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Cut:
    before: str
    matched: bool
    after: str


def cut(text: str, marker: str) -> Cut:
    if marker not in text:
        return Cut(before=text, matched=False, after="")

    start = text.index(marker)

    return Cut(before=text[:start], matched=True, after=text[start + len(marker) :])


def cut_last(text: str, marker: str) -> Cut:
    if marker not in text:
        return Cut(before=text, matched=False, after="")

    start = text.rindex(marker)

    return Cut(before=text[:start], matched=True, after=text[start + len(marker) :])
