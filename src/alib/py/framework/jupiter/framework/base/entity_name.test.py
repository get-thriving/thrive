"""Tests for the name of an entity."""

import pytest
from hypothesis import given
from hypothesis import strategies as st
from jupiter.framework.base.entity_name import (
    NOT_USED_NAME,
    EntityName,
    EntityNameDatabaseDecoder,
    EntityNameDatabaseEncoder,
)
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import RealmDecodingError


class _ProjectName(EntityName):
    """A kind of name, as the domain makes them."""


def test_names_order_as_text() -> None:
    """Names sort alphabetically."""
    assert sorted([EntityName("b"), EntityName("a")]) == [
        EntityName("a"),
        EntityName("b"),
    ]
    assert EntityName("b") > EntityName("a")


def test_names_do_not_compare_with_other_things() -> None:
    """A name is not less than a string."""
    with pytest.raises(Exception, match="Cannot compare"):
        _ = EntityName("a") < "b"


def test_the_placeholder_name() -> None:
    """The name for things that are not shown."""
    assert str(NOT_USED_NAME) == "NOT-USED"


def test_the_database_encoder_gives_the_text() -> None:
    """A name is stored as is."""
    assert EntityNameDatabaseEncoder(EntityName).encode(EntityName("Home")) == "Home"


def test_the_database_decoder_builds_the_kind_of_name_asked_for() -> None:
    """A subclass of name decodes to itself."""
    decoded = EntityNameDatabaseDecoder(_ProjectName).decode("Work")

    assert isinstance(decoded, _ProjectName)
    assert decoded == _ProjectName("Work")


def test_the_database_decoder_squeezes_the_spaces() -> None:
    """Leading, trailing and repeated spaces go."""
    decoded = EntityNameDatabaseDecoder(EntityName).decode("  Big   house  ")

    assert decoded == EntityName("Big house")


@given(name=st.text(alphabet=st.characters(categories=["L", "N"]), min_size=1))
def test_the_database_codecs_round_trip(name: str) -> None:
    """A clean name comes back the same."""
    value = EntityName(name)

    encoded = EntityNameDatabaseEncoder(EntityName).encode(value)

    assert EntityNameDatabaseDecoder(EntityName).decode(encoded) == value


@pytest.mark.parametrize("raw", ["", "    "])
def test_the_database_decoder_rejects_an_empty_name(raw: str) -> None:
    """A name has to say something."""
    with pytest.raises(InputValidationError):
        EntityNameDatabaseDecoder(EntityName).decode(raw)


def test_the_database_decoder_rejects_what_is_not_text() -> None:
    """A number is not a name."""
    with pytest.raises(RealmDecodingError):
        EntityNameDatabaseDecoder(EntityName).decode(3)


def test_the_database_decoder_rejects_a_name_of_more_than_one_line() -> None:
    """A name is one line of text."""
    with pytest.raises(InputValidationError, match="to match"):
        EntityNameDatabaseDecoder(EntityName).decode("Dune\nMessiah")
