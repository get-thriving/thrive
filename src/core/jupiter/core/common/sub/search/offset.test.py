"""Tests for how many results a search skips."""

import pytest
from jupiter.core.common.sub.search.offset import (
    SearchOffset,
    SearchOffsetDatabaseDecoder,
    SearchOffsetDatabaseEncoder,
)
from jupiter.framework.errors import InputValidationError


@pytest.mark.parametrize("raw", [0, 20, 1_000_000])
def test_an_offset_up_to_a_million_is_read(raw: int) -> None:
    assert SearchOffsetDatabaseDecoder().from_raw_int(raw) == SearchOffset(raw)


def test_an_offset_cannot_be_negative() -> None:
    with pytest.raises(InputValidationError, match="non negative"):
        SearchOffsetDatabaseDecoder().from_raw_int(-1)


def test_an_offset_is_at_most_a_million() -> None:
    with pytest.raises(InputValidationError, match="at most 1000000"):
        SearchOffsetDatabaseDecoder().from_raw_int(1_000_001)


def test_an_offset_is_written_as_its_number() -> None:
    assert SearchOffsetDatabaseEncoder().to_primitive(SearchOffset(40)) == 40
    assert str(SearchOffset(40)) == "40"
