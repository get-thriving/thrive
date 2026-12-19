"""Tests for the mutation id."""

import pytest
from jupiter.framework.base.mutation_id import (
    MutationId,
    MutationIdDatabaseDecoder,
    MutationIdDatabaseEncoder,
)
from jupiter.framework.realm.realm import RealmDecodingError


def test_new_makes_a_different_id_each_time() -> None:
    """Each user action has its own id."""
    assert MutationId.new() != MutationId.new()


def test_the_database_codecs_round_trip() -> None:
    """A new id is stored and read back as is."""
    value = MutationId.new()

    encoded = MutationIdDatabaseEncoder().encode(value)

    assert encoded == value.the_mutation_id
    assert MutationIdDatabaseDecoder().decode(encoded) == value


def test_the_database_decoder_reads_the_placeholder() -> None:
    """The bad id is a known value."""
    assert MutationIdDatabaseDecoder().decode("bad-mutation-id") == MutationId(
        "bad-mutation-id"
    )


@pytest.mark.parametrize(
    "raw",
    [
        3,
        "not-a-uuid",
        # A version 1 uuid is not one we make.
        "a8098c1a-f86e-11da-bd1a-00112444be1e",
    ],
)
def test_the_database_decoder_rejects_what_is_not_a_mutation_id(raw: object) -> None:
    """Only version 4 uuids and the placeholder are ids."""
    with pytest.raises(RealmDecodingError):
        MutationIdDatabaseDecoder().decode(raw)  # type: ignore[arg-type]
