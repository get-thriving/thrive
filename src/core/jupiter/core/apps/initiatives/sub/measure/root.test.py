"""Tests for an outcome or an effort."""

import pytest
from jupiter.core.apps.initiatives.sub.measure.role import InitiativeMeasureRole
from jupiter.core.apps.initiatives.sub.measure.root import InitiativeMeasure
from jupiter.core.apps.initiatives.sub.measure.target.big_plan import (
    InitiativeBigPlanTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.share import InitiativeShareTarget
from jupiter.core.apps.initiatives.sub.measure.target.times import InitiativeTimesTarget
from jupiter.core.apps.initiatives.testing.measures import checkpoints
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction

_HABIT = EntityLink.std("Habit", EntityId("7"))
_HALF = InitiativeShareTarget.new(checkpoints((50, None)))


def _a_measure() -> InitiativeMeasure:
    return InitiativeMeasure.new_measure(
        make_domain_context(),
        initiative_ref_id=EntityId("1"),
        role=InitiativeMeasureRole.EFFORT,
        subject=_HABIT,
        target=_HALF,
    )


def test_a_new_measure_is_what_it_was_made_of() -> None:
    """In its initiative."""
    measure = _a_measure()

    assert measure.initiative.ref_id == EntityId("1")
    assert measure.role is InitiativeMeasureRole.EFFORT
    assert (measure.subject, measure.target) == (_HABIT, _HALF)


def test_a_target_of_another_kind_is_refused() -> None:
    """When it is made, and when it changes."""
    by_the_end = InitiativeBigPlanTarget.new(None)

    with pytest.raises(InputValidationError):
        InitiativeMeasure.new_measure(
            make_domain_context(),
            initiative_ref_id=EntityId("1"),
            role=InitiativeMeasureRole.EFFORT,
            subject=_HABIT,
            target=by_the_end,
        )
    with pytest.raises(InputValidationError):
        _a_measure().update(
            make_domain_context(),
            role=UpdateAction.do_nothing(),
            target=UpdateAction.change_to(by_the_end),
        )


def test_the_role_and_the_target_change_on_their_own() -> None:
    """A share of a habit can become a number of times."""
    times = InitiativeTimesTarget.new(checkpoints((20, None)))

    moved = _a_measure().update(
        make_domain_context(),
        role=UpdateAction.change_to(InitiativeMeasureRole.OUTCOME),
        target=UpdateAction.do_nothing(),
    )
    counted = moved.update(
        make_domain_context(),
        role=UpdateAction.do_nothing(),
        target=UpdateAction.change_to(times),
    )

    assert (moved.role, moved.target) == (InitiativeMeasureRole.OUTCOME, _HALF)
    assert (counted.role, counted.target) == (InitiativeMeasureRole.OUTCOME, times)
