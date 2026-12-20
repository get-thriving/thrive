"""Tests for the links between time plans and the life plan."""

from jupiter.core.apps.time_plans.life_plan_links import (
    TimePlanAspectLink,
    TimePlanChapterLink,
    TimePlanGoalLink,
)
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId


def test_a_time_plan_links_to_a_chapter_once() -> None:
    """Keyed by the plan and the chapter."""
    link = TimePlanChapterLink.new_link(
        make_domain_context(), EntityId("1"), EntityId("2")
    )

    assert link.time_plan.ref_id == EntityId("1")
    assert link.chapter_ref_id == EntityId("2")
    assert link.raw_key == (EntityId("1"), EntityId("2"))


def test_a_time_plan_links_to_an_aspect_once() -> None:
    """Keyed by the plan and the aspect."""
    link = TimePlanAspectLink.new_link(
        make_domain_context(), EntityId("1"), EntityId("3")
    )

    assert link.time_plan.ref_id == EntityId("1")
    assert link.aspect_ref_id == EntityId("3")
    assert link.raw_key == (EntityId("1"), EntityId("3"))


def test_a_time_plan_links_to_a_goal_once() -> None:
    """Keyed by the plan and the goal."""
    link = TimePlanGoalLink.new_link(
        make_domain_context(), EntityId("1"), EntityId("4")
    )

    assert link.time_plan.ref_id == EntityId("1")
    assert link.goal_ref_id == EntityId("4")
    assert link.raw_key == (EntityId("1"), EntityId("4"))
    assert link.created_time == link.last_modified_time
