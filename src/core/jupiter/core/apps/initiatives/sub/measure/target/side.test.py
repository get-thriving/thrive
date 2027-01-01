"""Tests for the side of a value to be on."""

from jupiter.core.apps.initiatives.sub.measure.target.side import InitiativeTargetSide

_AT_MOST, _AT_LEAST = InitiativeTargetSide.AT_MOST, InitiativeTargetSide.AT_LEAST


def test_the_value_itself_is_enough() -> None:
    """On both sides."""
    assert [_AT_MOST.is_met(v, 85) for v in (84, 85, 86)] == [True, True, False]
    assert [_AT_LEAST.is_met(v, 85) for v in (84, 85, 86)] == [False, True, True]


def test_better_is_further_along() -> None:
    """Lower on one side, higher on the other, whichever comes first."""
    assert (_AT_MOST.better_of(90, 85), _AT_MOST.better_of(85, 90)) == (85, 85)
    assert (_AT_LEAST.better_of(90, 85), _AT_LEAST.better_of(85, 90)) == (90, 90)
