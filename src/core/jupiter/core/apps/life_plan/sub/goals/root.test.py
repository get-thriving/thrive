"""Tests for a goal of a life plan."""

from jupiter.core.apps.life_plan.sub.goals.name import GoalName
from jupiter.core.apps.life_plan.sub.goals.root import Goal
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


def _marathon() -> Goal:
    return Goal.new_goal(
        make_domain_context(),
        life_plan_ref_id=EntityId("1"),
        name=GoalName("Run a marathon"),
        aspect_ref_id=EntityId("2"),
        parent_goal_ref_id=EntityId("3"),
    )


def test_a_new_goal_is_what_it_was_made_of() -> None:
    """In its life plan, for its aspect, under its parent."""
    goal = _marathon()

    assert goal.life_plan.ref_id == EntityId("1")
    assert goal.name == GoalName("Run a marathon")
    assert goal.aspect_ref_id == EntityId("2")
    assert goal.parent_goal_ref_id == EntityId("3")


def test_an_update_changes_only_what_it_names() -> None:
    """A goal can also be moved to the top."""
    goal = _marathon()

    renamed = goal.update(
        make_domain_context(),
        name=UpdateAction.change_to(GoalName("Run a half marathon")),
        aspect_ref_id=UpdateAction.do_nothing(),
        parent_goal_ref_id=UpdateAction.do_nothing(),
    )
    moved = goal.update(
        make_domain_context(),
        name=UpdateAction.do_nothing(),
        aspect_ref_id=UpdateAction.change_to(EntityId("4")),
        parent_goal_ref_id=UpdateAction.change_to(None),
    )

    assert renamed.name == GoalName("Run a half marathon")
    assert renamed.aspect_ref_id == EntityId("2")
    assert renamed.parent_goal_ref_id == EntityId("3")
    assert moved.name == GoalName("Run a marathon")
    assert moved.aspect_ref_id == EntityId("4")
    assert moved.parent_goal_ref_id is None
