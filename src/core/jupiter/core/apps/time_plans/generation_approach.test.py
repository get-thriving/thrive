"""Tests for how time plans are generated."""

import pytest
from jupiter.core.apps.time_plans.generation_approach import TimePlanGenerationApproach
from jupiter.core.testing.codecs import read, stored_and_read_back

_BOTH = TimePlanGenerationApproach.BOTH_PLAN_AND_TASK
_ONLY = TimePlanGenerationApproach.ONLY_PLAN
_NONE = TimePlanGenerationApproach.NONE


@pytest.mark.parametrize(
    ("approach", "nothing", "plan", "task"),
    [
        (_BOTH, False, True, True),
        (_ONLY, False, True, False),
        (_NONE, True, False, False),
    ],
)
def test_an_approach_says_what_is_generated(
    approach: TimePlanGenerationApproach, nothing: bool, plan: bool, task: bool
) -> None:
    """A time plan, a planning task for it, or nothing at all."""
    assert approach.should_do_nothing is nothing
    assert approach.should_generate_a_time_plan is plan
    assert approach.should_not_generate_a_time_plan is not plan
    assert approach.should_generate_a_planning_task is task
    assert approach.should_not_generate_a_planning_task is not task


def test_an_approach_is_stored_and_read_back() -> None:
    """By its value."""
    assert stored_and_read_back(_ONLY) == _ONLY
    assert read(TimePlanGenerationApproach, "both-plan-and-task") == _BOTH
