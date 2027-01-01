"""Tests for where a metric should get to."""

import datetime

import pytest
from jupiter.core.apps.initiatives.sub.measure.target.metric import (
    InitiativeMetricTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.side import InitiativeTargetSide
from jupiter.core.apps.initiatives.testing.measures import checkpoints
from jupiter.core.testing.codecs import read, stored
from jupiter.framework.base.adate import ADate
from jupiter.framework.errors import InputValidationError

_AT_MOST = InitiativeTargetSide.AT_MOST
_START, _END = ADate.from_str("2026-01-01"), ADate.from_str("2026-12-31")


def test_it_is_stored_and_read() -> None:
    """With its side and for how long to hold it."""
    target = InitiativeMetricTarget.new(_AT_MOST, checkpoints((84.5, "2026-06-01")), 6)
    raw = stored(target)

    assert raw == {
        "kind": "metric",
        "side": "at-most",
        "checkpoints": [{"value": 84.5, "date": datetime.date(2026, 6, 1)}],
        "hold_for_months": 6,
    }
    assert read(InitiativeMetricTarget, raw) == target


def test_checkpoints_go_to_its_side() -> None:
    """Down for at most."""
    with pytest.raises(InputValidationError, match="should not go back"):
        InitiativeMetricTarget.new(
            _AT_MOST, checkpoints((85, "2026-03-01"), (90, None))
        )


def test_a_value_is_held_for_at_least_a_month() -> None:
    """Zero months is no hold, which is said with none."""
    with pytest.raises(InputValidationError, match="at least a month"):
        InitiativeMetricTarget.new(_AT_MOST, checkpoints((85, None)), 0)


def test_it_is_inside_the_initiative() -> None:
    """Down to the end of the time it is held for."""
    reached_by = checkpoints((85, "2026-06-30"))
    InitiativeMetricTarget.new(_AT_MOST, reached_by, 6).check_within(_START, _END)
    InitiativeMetricTarget.new(_AT_MOST, checkpoints((85, None))).check_within(
        _START, _END
    )

    with pytest.raises(InputValidationError, match="2025-12-31 should be in"):
        InitiativeMetricTarget.new(
            _AT_MOST, checkpoints((85, "2025-12-31"))
        ).check_within(_START, _END)
    with pytest.raises(InputValidationError, match="2027-01-30 should be in"):
        InitiativeMetricTarget.new(_AT_MOST, reached_by, 7).check_within(_START, _END)
    with pytest.raises(InputValidationError, match="2027-01-31 should be in"):
        # To be reached by the end there is no time left to hold it.
        InitiativeMetricTarget.new(_AT_MOST, checkpoints((85, None)), 1).check_within(
            _START, _END
        )
