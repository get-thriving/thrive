"""Tests for the things a user can do from the keyboard."""

import pytest
from jupiter.core.testing.codecs import stored, stored_and_read_back
from jupiter.core.users.sub.web_ui_settings.default_key_bindings import (
    default_key_bindings,
)
from jupiter.core.users.sub.web_ui_settings.keyboard_action import KeyboardAction


def test_every_action_has_a_default_binding() -> None:
    """So a new action is never left without a key."""
    assert set(default_key_bindings()) == set(KeyboardAction)


@pytest.mark.parametrize("action", list(KeyboardAction))
def test_an_action_is_stored_as_its_value(action: KeyboardAction) -> None:
    """And read back."""
    assert stored(action) == action.value
    assert stored_and_read_back(action) is action
