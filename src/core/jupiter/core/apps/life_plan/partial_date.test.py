"""Tests for the dates of a life plan."""

import pytest
from jupiter.core.apps.life_plan.partial_date import (
    MAX_AGE,
    PartialDate,
    PartialDateDatabaseDecoder,
    PartialDateDatabaseEncoder,
    PartialDateType,
)
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import RealmDecodingError

_BIRTHDAY = ADate.from_str("1990-05-20")
_TODAY = ADate.from_str("2026-06-15")
_MILESTONE = EntityId("7")
_MILESTONE_DAY = ADate.from_str("2012-09-01")


def _range(date: PartialDate) -> tuple[str, str]:
    milestones = {_MILESTONE: _MILESTONE_DAY}
    return (
        str(date.earliest_relative_to(_BIRTHDAY, _TODAY, milestones)),
        str(date.latest_relative_to(_BIRTHDAY, _TODAY, milestones)),
    )


@pytest.mark.parametrize(
    ("date", "earliest", "latest"),
    [
        (PartialDate.from_absolute_ymd(2020, 2, 29), "2020-02-29", "2020-02-29"),
        (PartialDate.from_absolute_ym(2020, 2), "2020-02-01", "2020-02-29"),
        (PartialDate.from_absolute_y(2020), "2020-01-01", "2020-12-31"),
        (PartialDate.from_relative_year(18), "2008-05-20", "2008-12-31"),
        (PartialDate.from_relative_decade(30), "2020-05-20", "2029-12-31"),
        (PartialDate.from_milestone(_MILESTONE), "2012-09-01", "2012-09-01"),
        (PartialDate.from_present(), "2026-06-15", "2026-06-15"),
        (PartialDate.from_start(), "1990-05-20", "1990-05-20"),
        (PartialDate.from_end(), "2090-05-20", "2090-05-20"),
    ],
)
def test_each_kind_of_date_spans_its_days(
    date: PartialDate, earliest: str, latest: str
) -> None:
    """A relative one from the birthday, the present at today."""
    assert _range(date) == (earliest, latest)


@pytest.mark.parametrize(
    "make",
    [
        lambda: PartialDate.from_absolute_ymd(1899, 1, 1),
        lambda: PartialDate.from_absolute_ymd(2101, 1, 1),
        lambda: PartialDate.from_absolute_ymd(2020, 13, 1),
        lambda: PartialDate.from_absolute_ymd(2020, 1, 0),
        lambda: PartialDate.from_absolute_ymd(2021, 2, 29),
        lambda: PartialDate.from_absolute_ymd(2020, 4, 31),
        lambda: PartialDate.from_absolute_ym(2020, 0),
        lambda: PartialDate.from_absolute_ym(1800, 1),
        lambda: PartialDate.from_absolute_y(2200),
        lambda: PartialDate.from_relative_year(-1),
        lambda: PartialDate.from_relative_year(MAX_AGE + 1),
        lambda: PartialDate.from_relative_decade(35),
        lambda: PartialDate.from_relative_decade(110),
    ],
)
def test_a_date_out_of_its_bounds_is_refused(make: object) -> None:
    """Years of the calendar or of a life, real days of the month, whole decades."""
    assert callable(make)
    with pytest.raises(InputValidationError):
        make()


def test_only_a_milestone_date_holds_its_milestone() -> None:
    """And only that milestone."""
    assert PartialDate.from_milestone(_MILESTONE).contains_milestone(_MILESTONE)
    assert not PartialDate.from_milestone(_MILESTONE).contains_milestone(EntityId("8"))
    assert not PartialDate.from_present().contains_milestone(_MILESTONE)


@pytest.mark.parametrize(
    ("date", "stored"),
    [
        (
            PartialDate.from_absolute_ymd(2020, 2, 29),
            "absolute-year-month-day 2020 2 29",
        ),
        (PartialDate.from_absolute_ym(2020, 2), "absolute-year-month 2020 2"),
        (PartialDate.from_absolute_y(2020), "absolute-year 2020"),
        (PartialDate.from_relative_year(18), "relative-year 18"),
        (PartialDate.from_relative_decade(30), "relative-decade 30"),
        (PartialDate.from_milestone(_MILESTONE), "milestone 7"),
        (PartialDate.from_present(), "present"),
        (PartialDate.from_start(), "start"),
        (PartialDate.from_end(), "end"),
    ],
)
def test_a_date_is_stored_as_text_and_read_back(date: PartialDate, stored: str) -> None:
    """Its kind, then its parts."""
    assert PartialDateDatabaseEncoder().encode(date) == stored
    assert PartialDateDatabaseDecoder().decode(stored) == date


@pytest.mark.parametrize(
    "stored", [12, "tomorrow", "absolute-year twenty", "relative-year", ""]
)
def test_what_is_not_a_stored_date_cannot_be_read(stored: object) -> None:
    """Not text, an unknown kind, or parts missing or not numbers."""
    with pytest.raises(RealmDecodingError):
        PartialDateDatabaseDecoder().decode(stored)  # type: ignore[arg-type]


def test_the_kinds_are_the_ones_known() -> None:
    """Their stored names."""
    assert PartialDateType.PERSENT.value == "present"
