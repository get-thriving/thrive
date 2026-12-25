"""Tests for the stats of a big plan."""

import pytest
from jupiter.core.apps.big_plans.stats import BigPlanStats
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


def test_new_stats_count_nothing_yet() -> None:
    """A big plan starts with no inbox tasks."""
    stats = BigPlanStats.new_stats(make_domain_context(), big_plan_ref_id=EntityId("4"))

    assert stats.big_plan.ref_id == EntityId("4")
    assert stats.all_inbox_tasks_cnt == 0
    assert stats.completed_inbox_tasks_cnt == 0


def test_stats_are_keyed_by_their_big_plan() -> None:
    """One record per big plan."""
    stats = BigPlanStats.new_stats(make_domain_context(), big_plan_ref_id=EntityId("4"))

    assert stats.raw_key == EntityId("4")


def test_stats_can_be_made_with_counts() -> None:
    """When they are worked out from the inbox tasks there are."""
    stats = BigPlanStats.new_stats_for_big_plan(
        make_domain_context(),
        big_plan_ref_id=EntityId("4"),
        all_inbox_tasks_cnt=5,
        completed_inbox_tasks_cnt=2,
    )

    assert stats.all_inbox_tasks_cnt == 5
    assert stats.completed_inbox_tasks_cnt == 2


@pytest.mark.parametrize(
    ("all_cnt", "completed_cnt", "message"),
    [
        (-1, 0, "negative inbox tasks"),
        (1, -1, "negative completed"),
        (1, 2, "more done inbox tasks"),
    ],
)
def test_stats_counts_make_sense(
    all_cnt: int, completed_cnt: int, message: str
) -> None:
    """None is negative, and no more are done than there are."""
    with pytest.raises(InputValidationError, match=message):
        BigPlanStats.new_stats_for_big_plan(
            make_domain_context(),
            big_plan_ref_id=EntityId("4"),
            all_inbox_tasks_cnt=all_cnt,
            completed_inbox_tasks_cnt=completed_cnt,
        )
