"""Tests for the name of a Slack channel."""

import pytest
from jupiter.core.push_integrations.sub.slack.channel_name import SlackChannelName
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import RealmDecodingError


@pytest.mark.parametrize("raw", ["general", "team-a", "ops.alerts", "q3_plans"])
def test_a_channel_name_is_lowercase_with_dots_dashes_and_underscores(
    raw: str,
) -> None:
    """Stored and read back as it is."""
    assert str(SlackChannelName(raw)) == raw
    assert stored_and_read_back(SlackChannelName(raw)) == SlackChannelName(raw)


def test_spaces_around_a_stored_name_are_dropped() -> None:
    """When read."""
    assert read(SlackChannelName, "  general ") == SlackChannelName("general")


@pytest.mark.parametrize("raw", ["", "General", "two words", "#general"])
def test_anything_else_is_refused(raw: str) -> None:
    """Made directly or read from storage."""
    with pytest.raises(InputValidationError):
        SlackChannelName(raw)
    with pytest.raises((InputValidationError, RealmDecodingError)):
        read(SlackChannelName, raw)
