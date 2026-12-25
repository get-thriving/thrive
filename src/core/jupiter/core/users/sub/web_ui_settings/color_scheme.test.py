"""Tests for the color scheme of the web app."""

import pytest
from jupiter.core.testing.codecs import stored, stored_and_read_back
from jupiter.core.users.sub.web_ui_settings.color_scheme import ColorScheme


def test_the_values() -> None:
    """Exactly these, as the clients know them."""
    assert [v.value for v in ColorScheme] == ["system", "light", "dark"]


@pytest.mark.parametrize("member", list(ColorScheme))
def test_a_value_is_stored_as_itself(member: ColorScheme) -> None:
    """And read back."""
    assert stored(member) == member.value
    assert stored_and_read_back(member) is member
