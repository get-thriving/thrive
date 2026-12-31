"""Tests for how a life plan is evaluated."""

import pytest
from jupiter.core.apps.life_plan.eval_approach import LifePlanEvalApproach
from jupiter.core.testing.codecs import read, stored_and_read_back


def test_with_a_task_an_eval_task_is_made() -> None:
    """And something is done."""
    task = LifePlanEvalApproach.TASK

    assert task.should_generate_an_eval_task
    assert not task.should_not_generate_an_eval_task
    assert not task.should_do_nothing


def test_with_none_nothing_is_done() -> None:
    """No eval task either."""
    none = LifePlanEvalApproach.NONE

    assert none.should_do_nothing
    assert none.should_not_generate_an_eval_task
    assert not none.should_generate_an_eval_task


@pytest.mark.parametrize("approach", list(LifePlanEvalApproach))
def test_an_approach_is_stored_as_its_value(approach: LifePlanEvalApproach) -> None:
    """And read back the same."""
    assert stored_and_read_back(approach) == approach
    assert read(LifePlanEvalApproach, approach.value) == approach
