"""Tests for when to have a big plan done by."""

import datetime

import pytest
from jupiter.core.apps.initiatives.sub.measure.target.big_plan import (
    InitiativeBigPlanTarget,
)
from jupiter.core.testing.codecs import read, stored
from jupiter.framework.base.adate import ADate
from jupiter.framework.errors import InputValidationError

_JUNE = ADate.from_str("2026-06-01")


def test_it_is_stored_and_read() -> None:
    """With its day, or at the end of the initiative."""
    target = InitiativeBigPlanTarget.new(_JUNE)
    raw = stored(target)

    assert raw == {"kind": "big-plan", "date": datetime.date(2026, 6, 1)}
    assert read(InitiativeBigPlanTarget, raw) == target


def test_it_is_inside_the_initiative() -> None:
    """Which its end always is."""
    start = ADate.from_str("2026-01-01")
    InitiativeBigPlanTarget.new(_JUNE).check_within(start, _JUNE)
    InitiativeBigPlanTarget.new(None).check_within(start, _JUNE)

    with pytest.raises(InputValidationError, match="2026-06-01 should be in"):
        InitiativeBigPlanTarget.new(_JUNE).check_within(start, _JUNE.subtract_days(1))
