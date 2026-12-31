"""Every kind of entity that something may hang off declares that it owns it.

Tags, contacts, places, notes, publishing, time blocks and inbox tasks hang off
other entities, through an owner link, and each says which kinds of entity it
may hang off. Archiving or removing an entity takes what it owns with it, but
only what it declares it owns (an `Owns*` link with that owner). Habits and the
events of a schedule once took contacts without declaring them, and kept them
after they were removed.
"""

import importlib
import pkgutil
from collections.abc import Iterator

import jupiter.core
import pytest
from jupiter.core.common.sub.contacts.sub.link.root import (
    ALLOWED_CONTACT_LINK_OWNER_TYPES,
    ContactLink,
)
from jupiter.core.common.sub.inbox_tasks.root import (
    ALLOWED_INBOX_TASK_OWNER_TYPES,
    InboxTask,
)
from jupiter.core.common.sub.locations.sub.link.root import (
    ALLOWED_LOCATION_LINK_OWNER_TYPES,
    LocationLink,
)
from jupiter.core.common.sub.notes.root import ALLOWED_NOTE_OWNER_TYPES, Note
from jupiter.core.common.sub.publish.sub.entity.root import (
    ALLOWED_PUBLISH_OWNER_TYPES,
    PublishEntity,
)
from jupiter.core.common.sub.tags.sub.link.root import (
    ALLOWED_TAG_LINK_OWNER_TYPES,
    TagLink,
)
from jupiter.core.common.sub.time_events.sub.full_days_block.root import (
    ALLOWED_TIME_EVENT_FULL_DAYS_OWNER_TYPES,
    TimeEventFullDaysBlock,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.root import (
    ALLOWED_TIME_EVENT_IN_DAY_OWNER_TYPES,
    TimeEventInDayBlock,
)
from jupiter.framework.entity import (
    ContainsLink,
    Entity,
    IsEntityLinkStd,
    OwnsLink,
)

_HANGING_OFF: list[tuple[type[Entity], frozenset[str]]] = [
    (TagLink, ALLOWED_TAG_LINK_OWNER_TYPES),
    (ContactLink, ALLOWED_CONTACT_LINK_OWNER_TYPES),
    (LocationLink, ALLOWED_LOCATION_LINK_OWNER_TYPES),
    (Note, ALLOWED_NOTE_OWNER_TYPES),
    (PublishEntity, ALLOWED_PUBLISH_OWNER_TYPES),
    (TimeEventFullDaysBlock, ALLOWED_TIME_EVENT_FULL_DAYS_OWNER_TYPES),
    (TimeEventInDayBlock, ALLOWED_TIME_EVENT_IN_DAY_OWNER_TYPES),
    (InboxTask, ALLOWED_INBOX_TASK_OWNER_TYPES),
]


def _all_subclasses(cls: type) -> Iterator[type]:
    for sub in cls.__subclasses__():
        yield sub
        yield from _all_subclasses(sub)


def _entities_by_name() -> dict[str, type]:
    for module in pkgutil.walk_packages(jupiter.core.__path__, "jupiter.core."):
        if not module.name.endswith(".test"):
            importlib.import_module(module.name)
    return {
        cls.__name__: cls
        for cls in _all_subclasses(Entity)
        if cls.__module__.startswith("jupiter.core.")
    }


def _owns(owner: type, kind: type[Entity], owner_type: str) -> bool:
    for klass in owner.__mro__:
        for field in vars(klass).values():
            if not isinstance(field, OwnsLink | ContainsLink):
                continue
            if field.the_type is not kind:
                continue
            if any(
                isinstance(value, IsEntityLinkStd) and value.the_type == owner_type
                for value in field.filters.values()
            ):
                return True
    return False


_ENTITIES = _entities_by_name()


@pytest.mark.parametrize(
    ("kind", "allowed"),
    _HANGING_OFF,
    ids=[kind.__name__ for kind, _ in _HANGING_OFF],
)
def test_every_allowed_owner_declares_what_hangs_off_it(
    kind: type[Entity], allowed: frozenset[str]
) -> None:
    """With an owner link of its own kind, so it goes with the entity."""
    unknown = sorted(owner for owner in allowed if owner not in _ENTITIES)
    undeclared = sorted(
        owner
        for owner in allowed
        if owner in _ENTITIES and not _owns(_ENTITIES[owner], kind, owner)
    )

    assert unknown == [], f"{kind.__name__} may hang off unknown kinds {unknown}"
    assert undeclared == [], (
        f"{', '.join(undeclared)} may own a {kind.__name__} but do not declare it"
    )


def test_there_are_owners_to_check() -> None:
    """The walk finds the entities, and a habit takes a contact."""
    assert "Habit" in ALLOWED_CONTACT_LINK_OWNER_TYPES
    assert _owns(_ENTITIES["Habit"], ContactLink, "Habit")
    assert not _owns(_ENTITIES["Habit"], ContactLink, "Chore")
