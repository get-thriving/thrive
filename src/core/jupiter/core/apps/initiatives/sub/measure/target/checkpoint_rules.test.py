"""Tests for the rules the checkpoints of every kind of target follow."""

import pytest
from jupiter.core.apps.initiatives.sub.measure.target.checkpoint_rules import (
    check_checkpoints,
    check_checkpoints_within,
    check_date_within,
    check_whole_numbers,
)
from jupiter.core.apps.initiatives.sub.measure.target.side import InitiativeTargetSide
from jupiter.core.apps.initiatives.testing.measures import checkpoints
from jupiter.framework.base.adate import ADate
from jupiter.framework.errors import InputValidationError

_START, _END = ADate.from_str("2026-01-01"), ADate.from_str("2026-12-31")


def test_checkpoints_go_forward() -> None:
    """In days and in values, where staying the same is fine."""
    check_checkpoints(checkpoints((50, "2026-03-01"), (50, "2026-06-01"), (90, None)))
    check_checkpoints(
        checkpoints((90, "2026-03-01"), (87, "2026-06-01"), (85, "2026-09-01")),
        InitiativeTargetSide.AT_MOST,
    )


def test_checkpoints_that_do_not_go_forward_are_refused() -> None:
    """Each with what is wrong with it."""
    with pytest.raises(InputValidationError, match="at least one checkpoint"):
        check_checkpoints([])
    with pytest.raises(InputValidationError, match="Only the last"):
        check_checkpoints(checkpoints((50, None), (75, "2026-06-01")))
    for date in ("2026-06-01", "2026-05-31"):
        with pytest.raises(InputValidationError, match="should be after"):
            check_checkpoints(checkpoints((50, "2026-06-01"), (75, date)))
    with pytest.raises(InputValidationError, match="from 50 to 49.5"):
        check_checkpoints(checkpoints((50, "2026-03-01"), (49.5, None)))
    with pytest.raises(InputValidationError, match="from 85 to 87"):
        check_checkpoints(
            checkpoints((85, "2026-03-01"), (87, None)), InitiativeTargetSide.AT_MOST
        )


@pytest.mark.parametrize("value", [float("nan"), float("inf")])
def test_a_checkpoint_is_a_number(value: float) -> None:
    """Which no comparison could be made with otherwise."""
    with pytest.raises(InputValidationError, match="should be a number"):
        check_checkpoints(checkpoints((value, None)))


def test_whole_numbers_are_from_one_to_the_most() -> None:
    """When there is a most."""
    check_whole_numbers(checkpoints((1, None), (100, None)), most=100)
    check_whole_numbers(checkpoints((365, None)))

    for value in (0, -1, 50.5, 101):
        with pytest.raises(InputValidationError, match="from 1 to 100"):
            check_whole_numbers(checkpoints((value, None)), most=100)
    for value in (0, 2.5):
        with pytest.raises(InputValidationError, match="at least 1"):
            check_whole_numbers(checkpoints((value, None)))


def test_a_date_is_in_the_initiative() -> None:
    """Its first and last days included."""
    check_date_within(_START, _START, _END)
    check_date_within(_END, _START, _END)

    for date in ("2025-12-31", "2027-01-01"):
        with pytest.raises(InputValidationError, match=f"The date {date} should"):
            check_date_within(ADate.from_str(date), _START, _END)


def test_every_checkpoint_is_in_the_initiative() -> None:
    """With only one at its end."""
    check_checkpoints_within(checkpoints((85, "2026-12-31")), _START, _END)
    check_checkpoints_within(checkpoints((90, "2026-12-30"), (85, None)), _START, _END)

    with pytest.raises(InputValidationError, match="The date 2027-01-01"):
        check_checkpoints_within(checkpoints((85, "2027-01-01")), _START, _END)
    with pytest.raises(InputValidationError, match="Only one checkpoint"):
        check_checkpoints_within(
            checkpoints((90, "2026-12-31"), (85, None)), _START, _END
        )
