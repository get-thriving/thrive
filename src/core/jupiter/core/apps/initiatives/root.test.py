"""Tests for an initiative."""

from typing import Any

import pytest
from jupiter.core.apps.initiatives.initiative_date import InitiativeDate
from jupiter.core.apps.initiatives.name import InitiativeName
from jupiter.core.apps.initiatives.root import Initiative
from jupiter.core.apps.initiatives.status import InitiativeStatus
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.errors import InputValidationError
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME
from jupiter.framework.update_action import UpdateAction

_LATER = DEFAULT_TEST_TIME.add_minutes(30)
_MUCH_LATER = DEFAULT_TEST_TIME.add_minutes(60)


def _an_initiative(
    start_date: str = "2027-Q1", end_date: str = "2027-12"
) -> Initiative:
    return Initiative.new_initiative(
        make_domain_context(),
        initiative_collection_ref_id=EntityId("1"),
        aspect_ref_id=EntityId("2"),
        chapter_ref_id=None,
        goal_ref_id=EntityId("3"),
        name=InitiativeName("Have health as a focus"),
        is_key=False,
        start_date=InitiativeDate(start_date),
        end_date=InitiativeDate(end_date),
    )


def _update(
    initiative: Initiative, at: Timestamp = _LATER, **changes: Any
) -> Initiative:
    fields: dict[str, UpdateAction[Any]] = {
        "name": UpdateAction.do_nothing(),
        "status": UpdateAction.do_nothing(),
        "aspect_ref_id": UpdateAction.do_nothing(),
        "chapter_ref_id": UpdateAction.do_nothing(),
        "goal_ref_id": UpdateAction.do_nothing(),
        "is_key": UpdateAction.do_nothing(),
        "start_date": UpdateAction.do_nothing(),
        "end_date": UpdateAction.do_nothing(),
    }
    fields.update(
        {field: UpdateAction.change_to(value) for field, value in changes.items()}
    )
    return initiative.update(make_domain_context(at), **fields)


def test_a_new_initiative_is_what_it_was_made_of() -> None:
    """In its collection and place in the life plan, not started."""
    initiative = _an_initiative()

    assert initiative.initiative_collection.ref_id == EntityId("1")
    assert initiative.aspect_ref_id == EntityId("2")
    assert initiative.chapter_ref_id is None
    assert initiative.goal_ref_id == EntityId("3")
    assert initiative.start_date == InitiativeDate("2027-Q1")
    assert initiative.end_date == InitiativeDate("2027-12")
    assert initiative.status == InitiativeStatus.NOT_STARTED
    assert (initiative.working_time, initiative.completed_time) == (None, None)


@pytest.mark.parametrize(
    ("start_date", "end_date"),
    [
        ("2027-07", "2027-07"),
        ("2027-08", "2027-Q3"),
        ("2027-Q3", "2027-07"),
        ("2027-Q3", "2031-Q4"),
    ],
)
def test_an_initiative_takes_a_month_or_more(start_date: str, end_date: str) -> None:
    """In units that may differ, and for as many years as it needs."""
    initiative = _an_initiative(start_date, end_date)

    assert initiative.start_date.first_day < initiative.end_date.last_day


@pytest.mark.parametrize(
    ("start_date", "end_date"),
    [("2027-08", "2027-07"), ("2027-Q3", "2027-06"), ("2027-10", "2027-Q3")],
)
def test_an_initiative_does_not_end_before_it_starts(
    start_date: str, end_date: str
) -> None:
    """Whatever the units."""
    with pytest.raises(InputValidationError, match="should not be before the start"):
        _an_initiative(start_date, end_date)


def test_an_update_changes_only_what_it_names() -> None:
    """The rest stays as it was."""
    initiative = _an_initiative()

    updated = _update(
        initiative,
        name=InitiativeName("Be healthy"),
        is_key=True,
        chapter_ref_id=EntityId("4"),
        goal_ref_id=None,
    )

    assert updated.name == InitiativeName("Be healthy")
    assert updated.is_key is True
    assert updated.chapter_ref_id == EntityId("4")
    assert updated.goal_ref_id is None
    assert updated.aspect_ref_id == EntityId("2")
    assert updated.end_date == InitiativeDate("2027-12")
    assert updated.status == InitiativeStatus.NOT_STARTED


def test_an_update_keeps_the_dates_in_order() -> None:
    """Against the date it does not change, too."""
    initiative = _an_initiative()

    with pytest.raises(InputValidationError, match="should not be before the start"):
        _update(initiative, start_date=InitiativeDate("2028-Q1"))
    moved = _update(
        initiative,
        start_date=InitiativeDate("2028-Q1"),
        end_date=InitiativeDate("2028-Q2"),
    )

    assert moved.start_date == InitiativeDate("2028-Q1")
    assert moved.end_date == InitiativeDate("2028-Q2")


def test_an_initiative_remembers_when_it_was_started_and_finished() -> None:
    """Each at the time of its own update, and not of later ones."""
    started = _update(_an_initiative(), status=InitiativeStatus.IN_PROGRESS)
    finished = _update(started, _MUCH_LATER, status=InitiativeStatus.FINISHED)
    renamed = _update(
        finished, _MUCH_LATER.add_minutes(1), name=InitiativeName("Be healthy")
    )

    assert (started.working_time, started.completed_time) == (_LATER, None)
    assert (finished.working_time, finished.completed_time) == (_LATER, _MUCH_LATER)
    assert (renamed.working_time, renamed.completed_time) == (_LATER, _MUCH_LATER)


def test_an_initiative_can_be_finished_at_once() -> None:
    """It was also started then."""
    finished = _update(_an_initiative(), status=InitiativeStatus.FINISHED)

    assert (finished.working_time, finished.completed_time) == (_LATER, _LATER)


def test_an_initiative_can_be_taken_back() -> None:
    """Which forgets that it was finished, then that it was started."""
    finished = _update(_an_initiative(), status=InitiativeStatus.FINISHED)

    reopened = _update(finished, _MUCH_LATER, status=InitiativeStatus.IN_PROGRESS)
    back = _update(reopened, _MUCH_LATER, status=InitiativeStatus.NOT_STARTED)

    assert (reopened.working_time, reopened.completed_time) == (_LATER, None)
    assert (back.working_time, back.completed_time) == (None, None)
