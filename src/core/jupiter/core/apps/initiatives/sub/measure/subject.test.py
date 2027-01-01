"""Tests for what can be an outcome or an effort."""

import pytest
from jupiter.core.apps.initiatives.sub.measure.role import InitiativeMeasureRole
from jupiter.core.apps.initiatives.sub.measure.subject import (
    INITIATIVE_SUBJECT_KINDS,
    check_subject,
)
from jupiter.core.apps.initiatives.sub.measure.target.big_plan import (
    InitiativeBigPlanTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.share import InitiativeShareTarget
from jupiter.core.apps.initiatives.sub.measure.target.times import InitiativeTimesTarget
from jupiter.core.apps.initiatives.testing.measures import checkpoints
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError

_ONE = EntityId("1")


def test_each_kind_has_a_bias() -> None:
    """Numbers and lists to where one gets, the rest to what one does."""
    assert {tag: kind.bias for tag, kind in INITIATIVE_SUBJECT_KINDS.items()} == {
        "Metric": InitiativeMeasureRole.OUTCOME,
        "SmartList": InitiativeMeasureRole.OUTCOME,
        "BigPlan": InitiativeMeasureRole.EFFORT,
        "Habit": InitiativeMeasureRole.EFFORT,
        "Chore": InitiativeMeasureRole.EFFORT,
    }


def test_each_kind_takes_its_own_targets() -> None:
    """A habit either how often or how many times."""
    share = InitiativeShareTarget.new(checkpoints((50, None)))
    check_subject(EntityLink.std("Habit", _ONE), share)
    check_subject(
        EntityLink.std("Chore", _ONE), InitiativeTimesTarget.new(checkpoints((5, None)))
    )
    check_subject(EntityLink.std("BigPlan", _ONE), InitiativeBigPlanTarget.new(None))

    with pytest.raises(InputValidationError, match="BigPlan does not take a share"):
        check_subject(EntityLink.std("BigPlan", _ONE), share)


@pytest.mark.parametrize(
    "subject", [EntityLink.std("TodoTask", _ONE), EntityLink("Habit", _ONE, "other")]
)
def test_nothing_else_can_be_in_an_initiative(subject: EntityLink) -> None:
    """Nor a part of something that can."""
    with pytest.raises(InputValidationError, match="cannot be an outcome"):
        check_subject(subject, InitiativeShareTarget.new(checkpoints((50, None))))
