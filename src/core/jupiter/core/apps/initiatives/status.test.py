"""Tests for the status of an initiative."""

import pytest
from jupiter.core.apps.initiatives.status import InitiativeStatus
from jupiter.core.testing.codecs import read, stored_and_read_back


@pytest.mark.parametrize(
    ("status", "started", "finished"),
    [
        (InitiativeStatus.NOT_STARTED, False, False),
        (InitiativeStatus.IN_PROGRESS, True, False),
        (InitiativeStatus.FINISHED, True, True),
    ],
)
def test_a_finished_initiative_was_started(
    status: InitiativeStatus, started: bool, finished: bool
) -> None:
    """One in progress is not finished."""
    assert status.is_started is started
    assert status.is_finished is finished


def test_a_status_goes_to_the_database_and_back() -> None:
    """As its value."""
    assert read(InitiativeStatus, "not-started") is InitiativeStatus.NOT_STARTED
    assert stored_and_read_back(InitiativeStatus.FINISHED) is InitiativeStatus.FINISHED
