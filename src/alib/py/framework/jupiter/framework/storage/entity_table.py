"""The table an entity is kept in, as the SQL storage engines lay it out.

Each field of the entity is a column, of the type its value is kept as. The
engines differ in how they keep times (with their timezone or not) and JSON,
which they say.
"""

import dataclasses
import types
import typing
from datetime import date, datetime
from typing import Any, Final, TypeGuard, TypeVar, get_args, get_origin

import pendulum
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.entity import Entity, ParentLink
from jupiter.framework.value import (
    AtomicValue,
    CompositeValue,
    EnumValue,
    SecretValue,
)
from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
)
from sqlalchemy.types import TypeEngine

# The fields every entity has, which are the first columns of its table.
_ENTITY_FIELDS: Final = frozenset(
    {
        "ref_id",
        "version",
        "archived",
        "created_time",
        "last_modified_time",
        "archived_time",
        "events",
    }
)

# What a column is of: a SQL type, or the class of one. SQLAlchemy's types are
# generic in the Python value they hold, and no one type parameter fits them all.
_ColumnType = TypeEngine[Any] | type[TypeEngine[Any]]  # type: ignore[explicit-any]

# How the plain Python types are kept, times aside.
_PLAIN_TYPES: Final[dict[object, _ColumnType]] = {
    bool: Boolean,
    int: Integer,
    float: Float,
    str: String,
    date: Date,
    pendulum.Date: Date,
}

_TIME_TYPES: Final = (datetime, pendulum.DateTime)

_BaseT = TypeVar("_BaseT")


def entity_table(
    entity_type: type[Entity],
    table_name: str,
    metadata: MetaData,
    *,
    timezone_aware: bool,
    json_type: type[JSON],
) -> Table:
    """The table for an entity, in the metadata."""
    time_type = DateTime(timezone=timezone_aware)
    table = Table(
        table_name,
        metadata,
        Column("ref_id", Integer, primary_key=True, autoincrement=True),
        Column("version", Integer, nullable=False),
        Column("archived", Boolean, nullable=False),
        Column("created_time", time_type, nullable=False),
        Column("last_modified_time", time_type, nullable=False),
        Column("archived_time", time_type, nullable=True),
        keep_existing=True,
    )

    for field in dataclasses.fields(entity_type):
        if field.name in _ENTITY_FIELDS:
            continue

        field_type, field_optional = _field_type(field)

        if field_type == ParentLink:
            if field_optional:
                raise Exception("Cannot have optional parent field")
            table.append_column(
                Column(
                    field.name + "_ref_id",
                    Integer,
                    ForeignKey(field.name + ".ref_id"),
                    nullable=False,
                )
            )
            continue

        column_type = _column_type(field_type, time_type, json_type)
        if column_type is None:
            raise Exception(
                f"Unsupported field type {field_type} for {entity_type.__name__}:{field.name}"
            )
        table.append_column(Column(field.name, column_type, nullable=field_optional))

    return table


def _field_type(
    field: dataclasses.Field[object],
) -> tuple[object, bool]:
    """The type of a field's value, and whether it can be missing."""
    field_args = get_args(field.type)
    if not _is_union(get_origin(field.type)):
        return field.type, False
    if all(arg is not type(None) for arg in field_args):
        return field.type, False
    if len(field_args) == 2:
        (the_type,) = (arg for arg in field_args if arg is not type(None))
        return the_type, True
    raise Exception(f"Not implemented - union {field.type}")


def _column_type(
    field_type: object, time_type: DateTime, json_type: type[JSON]
) -> _ColumnType | None:
    """What a value of a type is kept as, if it can be kept."""
    if field_type == EntityId:
        return Integer
    if field_type == Timestamp or field_type in _TIME_TYPES:
        return time_type
    if field_type in _PLAIN_TYPES:
        return _PLAIN_TYPES[field_type]

    origin = get_origin(field_type)
    if origin is not None:
        if origin in (list, set, dict):
            return json_type
        if _is_union(origin) and all(
            _is_class_of(arg, CompositeValue) for arg in get_args(field_type)
        ):
            return json_type
        return None

    if _is_class_of(field_type, EntityName):
        return String(100)
    if _is_class_of(field_type, AtomicValue):
        basic_type = field_type.base_type_hack()
        if basic_type in _TIME_TYPES:
            return time_type
        return _PLAIN_TYPES.get(basic_type)
    if _is_class_of(field_type, CompositeValue):
        return json_type
    if _is_class_of(field_type, EnumValue) or _is_class_of(field_type, SecretValue):
        return String
    return None


def _is_union(origin: object) -> bool:
    """Whether a generic type is a union: `A | B`, or `Union[A, B]`."""
    return origin is typing.Union or origin is types.UnionType


def _is_class_of(field_type: object, base: type[_BaseT]) -> TypeGuard[type[_BaseT]]:
    """Whether a type is a plain class that derives from a base."""
    return isinstance(field_type, type) and issubclass(field_type, base)
