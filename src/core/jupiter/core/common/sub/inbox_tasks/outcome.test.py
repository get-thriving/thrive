"""Tests for how an inbox task turned out."""

import dataclasses

import pytest
from jupiter.core.common.sub.inbox_tasks.outcome import InboxTaskOutcome
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink


def test_it_does_not_change() -> None:
    """It is something that happened."""
    outcome = InboxTaskOutcome(
        owner=EntityLink.std("Habit", EntityId("1")),
        due_date=ADate.from_str("2026-06-15"),
        done_time=None,
    )

    with pytest.raises(dataclasses.FrozenInstanceError):
        outcome.due_date = ADate.from_str("2026-06-16")  # type: ignore[misc]
