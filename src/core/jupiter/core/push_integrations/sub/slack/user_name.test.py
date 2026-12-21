"""Tests for the name of a Slack user."""

import pytest
from jupiter.core.push_integrations.sub.slack.user_name import SlackUserName
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import RealmDecodingError


def test_a_user_name_is_an_entity_name() -> None:
    """Stored and read back the same, and never read empty."""
    assert stored_and_read_back(SlackUserName("Ada Lovelace")) == SlackUserName(
        "Ada Lovelace"
    )
    assert read(SlackUserName, "Ada") == SlackUserName("Ada")
    with pytest.raises((InputValidationError, RealmDecodingError)):
        read(SlackUserName, "")
