"""Tests for the key that makes a doc once however often it is asked for."""

import pytest
from jupiter.core.apps.docs.sub.doc.idempotency_key import DocIdempotencyKey
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError

_UUID = "0b7c5b0e-6a39-4c55-9d8e-2c1f4e2b7a10"


def test_a_key_is_stored_and_read_back() -> None:
    """As is."""
    key = DocIdempotencyKey(_UUID)

    assert str(key) == _UUID
    assert stored_and_read_back(key) == key


def test_a_key_has_four_to_thirty_six_characters() -> None:
    """A uuid fits, exactly."""
    assert read(DocIdempotencyKey, "abcd") == DocIdempotencyKey("abcd")
    assert read(DocIdempotencyKey, _UUID) == DocIdempotencyKey(_UUID)
    for wrong, why in (
        ("", "empty"),
        ("   ", "empty"),
        ("abc", "longer than 3"),
        (_UUID + "x", "at most 36"),
    ):
        with pytest.raises(InputValidationError, match=why):
            read(DocIdempotencyKey, wrong)


def test_keys_are_ordered_by_their_text() -> None:
    """And only among themselves."""
    assert DocIdempotencyKey("aaaa") < DocIdempotencyKey("bbbb")
    assert sorted([DocIdempotencyKey("bbbb"), DocIdempotencyKey("aaaa")]) == [
        DocIdempotencyKey("aaaa"),
        DocIdempotencyKey("bbbb"),
    ]
    with pytest.raises(Exception, match="Cannot compare"):
        assert DocIdempotencyKey("aaaa") < "bbbb"
