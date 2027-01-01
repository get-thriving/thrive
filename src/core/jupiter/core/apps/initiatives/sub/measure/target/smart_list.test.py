"""Tests for the smart-list target."""

import datetime

import pytest
from jupiter.core.apps.initiatives.sub.measure.target.smart_list import (
    InitiativeSmartListTarget,
)
from jupiter.core.apps.initiatives.testing.measures import checkpoints
from jupiter.core.testing.codecs import read, stored
from jupiter.framework.base.adate import ADate
from jupiter.framework.errors import InputValidationError

_TARGET = InitiativeSmartListTarget.new(checkpoints((50, "2026-03-01"), (90, None)))


def test_it_is_stored_and_read() -> None:
    """With its kind, which tells it from the other targets."""
    raw = stored(_TARGET)

    assert raw == {
        "kind": "smart-list",
        "checkpoints": [
            {"value": 50, "date": datetime.date(2026, 3, 1)},
            {"value": 90, "date": None},
        ],
    }
    assert read(InitiativeSmartListTarget, raw) == _TARGET


def test_what_it_cannot_be_is_refused() -> None:
    """Checkpoints that go back, or values there are none of."""
    with pytest.raises(InputValidationError, match="should not go back"):
        InitiativeSmartListTarget.new(checkpoints((50, "2026-03-01"), (40, None)))
    with pytest.raises(InputValidationError, match="Expected a whole number"):
        InitiativeSmartListTarget.new(checkpoints((101, None)))


def test_it_is_inside_the_initiative() -> None:
    """Or it is refused."""
    start = ADate.from_str("2026-01-01")
    _TARGET.check_within(start, ADate.from_str("2026-12-31"))

    with pytest.raises(InputValidationError, match="2026-03-01 should be in"):
        _TARGET.check_within(start, ADate.from_str("2026-02-28"))
