"""Tests for tag name."""

import pytest
from jupiter.core.common.sub.tags.sub.tag.name import TagName
from jupiter.framework.errors import InputValidationError


def test_construction() -> None:
    tag_name = TagName("tag-name")
    assert str(tag_name) == "tag-name"


@pytest.mark.parametrize("raw", ["two words", "-leading", "tag!"])
def test_a_tag_is_letters_digits_and_dashes(raw: str) -> None:
    """Anything else is refused."""
    with pytest.raises(InputValidationError, match="to match"):
        TagName(raw)
