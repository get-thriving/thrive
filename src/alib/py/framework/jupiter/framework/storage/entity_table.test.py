"""Tests for the table an entity is kept in."""

from datetime import date, datetime

import pendulum
import pytest
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.entity import ParentLink, RootEntity, entity
from jupiter.framework.storage.entity_table import entity_table
from jupiter.framework.testing.sample.book import Book
from jupiter.framework.value import (
    AtomicValue,
    CompositeValue,
    EnumValue,
    SecretValue,
    enum_value,
    secret_value,
    value,
)
from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    Integer,
    MetaData,
    String,
    Table,
)
from sqlalchemy.dialects.postgresql import JSONB


@value
class _Flag(AtomicValue[bool]):
    """A yes or no."""


@value
class _Count(AtomicValue[int]):
    """How many."""


@value
class _Weight(AtomicValue[float]):
    """How heavy."""


@value
class _Code(AtomicValue[str]):
    """A code."""


@value
class _Day(AtomicValue[date]):
    """A day."""


@value
class _Moment(AtomicValue[datetime]):
    """A moment."""


@value
class _PendulumDay(AtomicValue[pendulum.Date]):
    """A day, as pendulum has it."""


@value
class _PendulumMoment(AtomicValue[pendulum.DateTime]):
    """A moment, as pendulum has it."""


@value
class _Pair(CompositeValue):
    """Two numbers."""

    first: int
    second: int


@value
class _Note(CompositeValue):
    """A line of text."""

    text: str


@enum_value
class _Mood(EnumValue):
    """How it feels."""

    HAPPY = "happy"


@secret_value
class _Token(SecretValue):
    """A secret."""

    token: str


@entity
class _Everything(RootEntity):
    """An entity with a field of each kind the tables can keep."""

    owner: EntityId
    seen_at: Timestamp
    flag: bool
    count: int
    weight: float
    label: str
    day: date
    moment: datetime
    pendulum_day: pendulum.Date
    pendulum_moment: pendulum.DateTime
    title: EntityName
    a_flag: _Flag
    a_count: _Count
    a_weight: _Weight
    a_code: _Code
    a_day: _Day
    a_moment: _Moment
    a_pendulum_day: _PendulumDay
    a_pendulum_moment: _PendulumMoment
    pair: _Pair
    pair_or_note: _Pair | _Note
    mood: _Mood
    token: _Token
    tags: list[str]
    seen: set[str]
    extras: dict[str, str]
    maybe_count: int | None
    maybe_label: None | str


def _table(entity_type: type[RootEntity], *, timezone_aware: bool = False) -> Table:
    return entity_table(
        entity_type,
        "a_table",
        MetaData(),
        timezone_aware=timezone_aware,
        json_type=JSONB if timezone_aware else JSON,
    )


def test_each_field_is_a_column_of_the_type_its_value_is_kept_as() -> None:
    """Numbers, text, days, times, JSON: by the field, or its value's base type."""
    columns = {c.name: type(c.type) for c in _table(_Everything).columns}

    assert columns == {
        "ref_id": Integer,
        "version": Integer,
        "archived": Boolean,
        "created_time": DateTime,
        "last_modified_time": DateTime,
        "archived_time": DateTime,
        "archival_reason": String,
        "owner": Integer,
        "seen_at": DateTime,
        "flag": Boolean,
        "count": Integer,
        "weight": Float,
        "label": String,
        "day": Date,
        "moment": DateTime,
        "pendulum_day": Date,
        "pendulum_moment": DateTime,
        "title": String,
        "a_flag": Boolean,
        "a_count": Integer,
        "a_weight": Float,
        "a_code": String,
        "a_day": Date,
        "a_moment": DateTime,
        "a_pendulum_day": Date,
        "a_pendulum_moment": DateTime,
        "pair": JSON,
        "pair_or_note": JSON,
        "mood": String,
        "token": String,
        "tags": JSON,
        "seen": JSON,
        "extras": JSON,
        "maybe_count": Integer,
        "maybe_label": String,
    }


def test_a_name_is_short_text() -> None:
    """At most a hundred characters."""
    table = _table(_Everything)

    assert table.c.title.type.length == 100  # type: ignore[attr-defined]


def test_only_a_field_that_can_be_missing_can_be_null() -> None:
    """Whichever side of the union the None is on."""
    table = _table(_Everything)

    assert table.c.maybe_count.nullable
    assert table.c.maybe_label.nullable
    assert not table.c.count.nullable
    assert table.c.archived_time.nullable
    assert not table.c.created_time.nullable


def test_times_keep_their_timezone_and_json_its_type_as_the_engine_says() -> None:
    """Postgres keeps both, SQLite neither."""
    sqlite = _table(_Everything)
    postgres = _table(_Everything, timezone_aware=True)

    assert not sqlite.c.created_time.type.timezone  # type: ignore[attr-defined]
    assert not sqlite.c.moment.type.timezone  # type: ignore[attr-defined]
    assert postgres.c.created_time.type.timezone  # type: ignore[attr-defined]
    assert postgres.c.moment.type.timezone  # type: ignore[attr-defined]
    assert postgres.c.a_pendulum_moment.type.timezone  # type: ignore[attr-defined]
    assert type(sqlite.c.pair.type) is JSON
    assert type(postgres.c.pair.type) is JSONB
    assert type(postgres.c.tags.type) is JSONB


def test_the_parent_is_a_foreign_key_to_its_table() -> None:
    """Named for the parent, with `_ref_id`, and never null."""
    table = entity_table(Book, "book", MetaData(), timezone_aware=False, json_type=JSON)

    assert not table.c.shelf_ref_id.nullable
    assert [fk.target_fullname for fk in table.c.shelf_ref_id.foreign_keys] == [
        "shelf.ref_id"
    ]


def test_a_parent_cannot_be_missing() -> None:
    """An entity always has its parent."""

    @entity
    class _Orphan(RootEntity):
        parent: ParentLink | None

    with pytest.raises(Exception, match="Cannot have optional parent field"):
        _table(_Orphan)


@pytest.mark.parametrize(
    ("kind", "message"),
    [
        (int | str | None, "Not implemented - union"),
        (int | str, "Unsupported field type"),
        (tuple[int, int], "Unsupported field type"),
        (complex, "Unsupported field type"),
        ("SomeName", "Unsupported field type"),
    ],
    ids=["a-union-of-three", "not-only-composites", "a-tuple", "complex", "a-name"],
)
def test_a_field_the_tables_cannot_keep_is_refused(kind: object, message: str) -> None:
    """With the entity and the field named."""
    strange = type(
        "_Strange",
        (RootEntity,),
        {"__annotations__": {"thing": kind}, "__module__": __name__},
    )

    with pytest.raises(Exception, match=message):
        _table(entity(strange))


def test_an_atomic_value_of_a_type_the_tables_cannot_keep_is_refused() -> None:
    """Its base type has no column type."""

    @value
    class _Complex(AtomicValue[complex]):  # type: ignore[type-var]
        """A complex number."""

    @entity
    class _Strange(RootEntity):
        thing: _Complex

    with pytest.raises(Exception, match="Unsupported field type"):
        _table(_Strange)
