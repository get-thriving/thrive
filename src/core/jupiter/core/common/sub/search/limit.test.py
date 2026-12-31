"""Tests for the most results a search gives."""

import pytest
from jupiter.core.common.sub.search.limit import (
    SearchLimit,
    SearchLimitDatabaseDecoder,
    SearchLimitDatabaseEncoder,
)
from jupiter.framework.errors import InputValidationError


@pytest.mark.parametrize("raw", [1, 10, 100])
def test_a_limit_from_one_to_a_hundred_is_read(raw: int) -> None:
    assert SearchLimitDatabaseDecoder().from_raw_int(raw) == SearchLimit(raw)


@pytest.mark.parametrize("raw", [0, -1])
def test_a_limit_must_be_positive(raw: int) -> None:
    with pytest.raises(InputValidationError, match="positive"):
        SearchLimitDatabaseDecoder().from_raw_int(raw)


def test_a_limit_is_at_most_a_hundred() -> None:
    with pytest.raises(InputValidationError, match="at most 100"):
        SearchLimitDatabaseDecoder().from_raw_int(101)


def test_a_limit_is_written_as_its_number() -> None:
    assert SearchLimitDatabaseEncoder().to_primitive(SearchLimit(20)) == 20
    assert str(SearchLimit(20)) == "20"
