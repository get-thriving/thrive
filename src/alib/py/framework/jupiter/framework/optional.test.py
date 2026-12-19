"""Tests for the helpers for optional types."""

from typing import Optional, Union

import pytest
from jupiter.framework.optional import normalize_optional


@pytest.mark.parametrize(
    "the_type",
    [
        int | None,
        None | int,
        Optional[int],
        Union[int, None],
        Union[None, int],
    ],
)
def test_an_optional_gives_its_inner_type(the_type: type) -> None:
    """Every way of spelling an optional is found."""
    assert normalize_optional(the_type) == (int, True)


@pytest.mark.parametrize(
    "the_type", [int, str | int, int | str | None, list[int], dict[str, int]]
)
def test_other_types_are_left_alone(the_type: type) -> None:
    """Unions of more than one real type, and generics, are not optionals."""
    assert normalize_optional(the_type) == (the_type, False)
