from collections.abc import Mapping
from dataclasses import dataclass, replace

from savegame_editor.resources.catalogue import CATEGORIES
from savegame_editor.resources.resource import (
    CategoryTitle,
    Resource,
    ResourceName,
    SectionTitle,
)


@dataclass(frozen=True, slots=True)
class Row:
    resource: Resource
    category: CategoryTitle
    section: SectionTitle
    recorded: int
    value: int
    enabled: bool

    @property
    def is_changed(self) -> bool:
        return self.value != self.recorded


@dataclass(frozen=True, slots=True)
class Form:
    rows: tuple[Row, ...]

    def rows_of(self, category: CategoryTitle) -> list[Row]:
        return [row for row in self.rows if row.category == category]


def opened_form(recorded: Mapping[ResourceName, int]) -> Form:
    return Form(
        rows=tuple(
            Row(
                resource=resource,
                category=category.title,
                section=section.title,
                recorded=recorded.get(resource.name, 0),
                value=recorded.get(resource.name, 0),
                enabled=resource.name in recorded or not category.must_be_found,
            )
            for category in CATEGORIES
            for section in category.sections
            for resource in section.resources
        )
    )


def with_value(form: Form, name: ResourceName, value: int) -> Form:
    return Form(
        rows=tuple(
            replace(row, value=value) if row.resource.name == name else row
            for row in form.rows
        )
    )


def with_unfound_enabled(form: Form, category: CategoryTitle) -> Form:
    return Form(
        rows=tuple(
            replace(row, enabled=row.enabled or row.category == category)
            for row in form.rows
        )
    )


def with_plenty(form: Form) -> Form:
    return Form(
        rows=tuple(
            replace(row, value=max(row.value, row.resource.plenty))
            if row.enabled
            else row
            for row in form.rows
        )
    )


def changes(form: Form) -> dict[ResourceName, int]:
    return {row.resource.name: row.value for row in form.rows if row.is_changed}
