"""Tests for where a time plan comes from."""

from jupiter.core.apps.time_plans.source import TimePlanSource
from jupiter.core.testing.codecs import read, stored_and_read_back


def test_only_a_plan_made_by_hand_can_be_changed_by_hand() -> None:
    """A generated one follows its settings."""
    assert TimePlanSource.USER.allow_user_changes
    assert not TimePlanSource.GENERATED.allow_user_changes


def test_a_source_is_stored_and_read_back() -> None:
    """By its value."""
    assert stored_and_read_back(TimePlanSource.GENERATED) == TimePlanSource.GENERATED
    assert read(TimePlanSource, "user") == TimePlanSource.USER
