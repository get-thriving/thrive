"""Tests for the text searched for."""

import pytest
from jupiter.core.common.sub.search.query import (
    SearchQuery,
    SearchQueryDatabaseDecoder,
    SearchQueryDatabaseEncoder,
)
from jupiter.framework.errors import InputValidationError


def test_a_query_is_read_without_the_spaces_around_it() -> None:
    assert SearchQueryDatabaseDecoder().from_raw_str("  buy milk ") == SearchQuery(
        "buy milk"
    )


@pytest.mark.parametrize("raw", ["", "   ", "\t\n"])
def test_a_query_cannot_be_empty(raw: str) -> None:
    with pytest.raises(InputValidationError, match="non empty"):
        SearchQueryDatabaseDecoder().from_raw_str(raw)


def test_a_query_is_written_as_its_text() -> None:
    assert SearchQueryDatabaseEncoder().to_primitive(SearchQuery("milk")) == "milk"
    assert str(SearchQuery("milk")) == "milk"
