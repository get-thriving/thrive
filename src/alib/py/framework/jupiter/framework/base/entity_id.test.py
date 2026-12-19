"""Tests for the entity id."""

import pytest
from hypothesis import given
from hypothesis import strategies as st
from jupiter.framework.base.entity_id import (
    BAD_REF_ID,
    EntityId,
    EntityIdDatabaseDecoder,
    EntityIdDatabaseEncoder,
    EntityIdWebEncoder,
)
from jupiter.framework.realm.realm import RealmDecodingError


def test_as_int_reads_the_number() -> None:
    """Ids are numbers kept as text."""
    assert EntityId("42").as_int() == 42


def test_the_bad_id_is_minus_one() -> None:
    """The placeholder id has a number no row has."""
    assert BAD_REF_ID.as_int() == -1
    assert str(BAD_REF_ID) == "bad-entity-id"


def test_numeric_ids_order_as_numbers() -> None:
    """Id 10 comes after id 9, not before it as text would have it."""
    ids = [EntityId("10"), EntityId("9"), EntityId("100"), EntityId("1")]

    assert sorted(ids) == [
        EntityId("1"),
        EntityId("9"),
        EntityId("10"),
        EntityId("100"),
    ]


@given(left=st.integers(min_value=0), right=st.integers(min_value=0))
def test_numeric_ordering_matches_the_numbers(left: int, right: int) -> None:
    """For any two numeric ids, the order is that of their numbers."""
    assert (EntityId(str(left)) < EntityId(str(right))) == (left < right)


def test_other_ids_order_as_text() -> None:
    """Ids that are not numbers order as text."""
    assert EntityId("abc") < EntityId("abd")
    assert EntityId("9") < EntityId("bad-entity-id")


def test_ids_do_not_compare_with_other_things() -> None:
    """An id is not less than a number."""
    with pytest.raises(Exception, match="Cannot compare"):
        _ = EntityId("1") < 2


def test_ids_are_hashable() -> None:
    """Equal ids are one key."""
    assert len({EntityId("1"), EntityId("1"), EntityId("2")}) == 2


@given(the_id=st.integers(min_value=0))
def test_the_database_codecs_round_trip(the_id: int) -> None:
    """The database keeps the id as a number."""
    value = EntityId(str(the_id))

    encoded = EntityIdDatabaseEncoder().encode(value)

    assert encoded == the_id
    assert EntityIdDatabaseDecoder().decode(encoded) == value


def test_the_database_decoder_reads_strings() -> None:
    """A string id reads as is."""
    assert EntityIdDatabaseDecoder().decode("7") == EntityId("7")


def test_the_database_decoder_rejects_other_things() -> None:
    """A float is not an id."""
    with pytest.raises(RealmDecodingError):
        EntityIdDatabaseDecoder().decode(1.5)


def test_the_web_encoder_keeps_the_text() -> None:
    """The web gets ids as strings."""
    assert EntityIdWebEncoder().encode(EntityId("12")) == "12"
