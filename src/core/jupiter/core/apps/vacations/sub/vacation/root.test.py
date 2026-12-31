"""Tests for a vacation."""

import pytest
from jupiter.core.apps.vacations.sub.vacation.name import VacationName
from jupiter.core.apps.vacations.sub.vacation.root import Vacation
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction


def _day(raw: str) -> ADate:
    return ADate.from_str(raw)


def _a_vacation(start: str = "2026-07-01", end: str = "2026-07-10") -> Vacation:
    return Vacation.new_vacation(
        make_domain_context(),
        vacation_collection_ref_id=EntityId("1"),
        name=VacationName("Beach"),
        start_date=_day(start),
        end_date=_day(end),
    )


def test_a_new_vacation_is_what_it_was_made_of() -> None:
    """In its collection, with its name and days."""
    vacation = _a_vacation()

    assert vacation.vacation_collection.ref_id == EntityId("1")
    assert vacation.name == VacationName("Beach")
    assert (vacation.start_date, vacation.end_date) == (
        _day("2026-07-01"),
        _day("2026-07-10"),
    )


@pytest.mark.parametrize("end", ["2026-06-30", "2026-07-01"])
def test_a_vacation_ends_after_it_starts(end: str) -> None:
    """Not before, and not on the same day."""
    with pytest.raises(InputValidationError, match="start date after the end date"):
        _a_vacation("2026-07-01", end)


def test_an_update_changes_only_what_it_names() -> None:
    """And keeps the days in order."""
    vacation = _a_vacation()

    later = vacation.update(
        make_domain_context(),
        name=UpdateAction.do_nothing(),
        start_date=UpdateAction.do_nothing(),
        end_date=UpdateAction.change_to(_day("2026-07-14")),
    )

    assert later.name == vacation.name
    assert later.start_date == vacation.start_date
    assert later.end_date == _day("2026-07-14")
    with pytest.raises(InputValidationError, match="start date after the end date"):
        vacation.update(
            make_domain_context(),
            name=UpdateAction.do_nothing(),
            start_date=UpdateAction.change_to(_day("2026-07-11")),
            end_date=UpdateAction.do_nothing(),
        )


@pytest.mark.parametrize(
    ("start", "end", "inside"),
    [
        ("2026-07-01", "2026-07-10", True),
        ("2026-07-03", "2026-07-05", True),
        ("2026-06-30", "2026-07-05", False),
        ("2026-07-05", "2026-07-11", False),
    ],
)
def test_a_range_is_in_the_vacation_when_it_is_all_inside(
    start: str, end: str, inside: bool
) -> None:
    """The ends count as inside."""
    assert _a_vacation().is_in_vacation(_day(start), _day(end)) is inside
