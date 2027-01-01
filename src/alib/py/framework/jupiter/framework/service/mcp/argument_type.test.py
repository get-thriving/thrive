"""Tests for the types that the arguments of the MCP tools are declared with."""

from typing import Any

import pytest
from jupiter.framework.service.mcp.argument_type import argument_type
from jupiter.framework.testing.sample_web_api_client import (
    BookCard,
    Dimensions,
    Genre,
    Opaque,
    ShelfCounts,
    Unset,
)
from pydantic import TypeAdapter, ValidationError

_DUNE = {
    "ref_id": "1",
    "name": "Dune",
    "genre": "fiction",
    "dimensions": {"width_mm": 108, "height_mm": 174},
}


def _adapter(tp: Any) -> TypeAdapter[Any]:  # type: ignore[explicit-any]
    return TypeAdapter(argument_type(tp, Unset))


def test_what_is_not_an_object_stays_as_it_was() -> None:
    assert argument_type(str, Unset) is str
    assert argument_type(Genre, Unset) is str
    assert argument_type(list[int], Unset) == list[int]
    assert argument_type(int | None, Unset) == int | None


def test_an_object_is_spelled_out() -> None:
    """Its fields, the ones it needs, and the values of its enums."""
    schema = _adapter(BookCard).json_schema()

    assert set(schema["properties"]) == {
        "ref_id",
        "name",
        "genre",
        "dimensions",
        "sequel",
        "see_also",
    }
    assert set(schema["required"]) == {"ref_id", "name", "genre", "dimensions"}
    assert schema["properties"]["genre"]["enum"] == [it.value for it in Genre]
    assert schema["additionalProperties"] is False
    assert set(schema["$defs"]["Dimensions"]["properties"]) == {
        "width_mm",
        "height_mm",
    }


def test_an_object_is_taken_as_a_dictionary() -> None:
    """And one within itself is any object, or null where it may be."""
    book = {**_DUNE, "sequel": {"name": "Dune Messiah"}, "see_also": [_DUNE]}

    assert _adapter(BookCard).validate_python(book) == book
    assert _adapter(BookCard).validate_python({**_DUNE, "sequel": None})


def test_a_field_an_object_does_not_have_is_refused() -> None:
    with pytest.raises(ValidationError, match="titel"):
        _adapter(BookCard).validate_python({**_DUNE, "titel": "Dune"})


def test_an_object_of_any_fields_is_any_object() -> None:
    for tp in (ShelfCounts, Opaque):
        assert _adapter(tp).validate_python({"7": 1}) == {"7": 1}


def test_one_of_several_objects_is_told_by_its_fields() -> None:
    adapter = _adapter(list[Dimensions | BookCard])

    assert adapter.validate_python([_DUNE, _DUNE["dimensions"]]) == [
        _DUNE,
        _DUNE["dimensions"],
    ]
