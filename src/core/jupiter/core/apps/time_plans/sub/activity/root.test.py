"""Tests for an activity of a time plan."""

from collections.abc import Callable

import pytest
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.apps.time_plans.sub.activity.target import TimePlanActivityTarget
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.context import DomainContext
from jupiter.framework.update_action import UpdateAction

_FINISH = TimePlanActivityKind.FINISH
_MUST = TimePlanActivityFeasability.MUST_DO

_Maker = Callable[..., TimePlanActivity]

_MAKERS: list[tuple[_Maker, str, str, str, TimePlanActivityTarget]] = [
    (
        TimePlanActivity.new_activity_for_inbox_task,
        "inbox_task_ref_id",
        "InboxTask",
        "inbox-task",
        TimePlanActivityTarget.INBOX_TASK,
    ),
    (
        TimePlanActivity.new_activity_for_todo_task,
        "todo_task_ref_id",
        "TodoTask",
        "todo-task",
        TimePlanActivityTarget.TODO_TASK,
    ),
    (
        TimePlanActivity.new_activity_for_habit,
        "habit_ref_id",
        "Habit",
        "habit",
        TimePlanActivityTarget.HABIT,
    ),
    (
        TimePlanActivity.new_activity_for_habit_stack,
        "habit_stack_ref_id",
        "HabitStack",
        "habit-stack",
        TimePlanActivityTarget.HABIT_STACK,
    ),
    (
        TimePlanActivity.new_activity_for_chore,
        "chore_ref_id",
        "Chore",
        "chore",
        TimePlanActivityTarget.CHORE,
    ),
    (
        TimePlanActivity.new_activity_for_chore_stack,
        "chore_stack_ref_id",
        "ChoreStack",
        "chore-stack",
        TimePlanActivityTarget.CHORE_STACK,
    ),
    (
        TimePlanActivity.new_activity_for_big_plan,
        "big_plan_ref_id",
        "BigPlan",
        "big-plan",
        TimePlanActivityTarget.BIG_PLAN,
    ),
]


def _make(
    maker: _Maker, field: str, ctx: DomainContext | None = None
) -> TimePlanActivity:
    return maker(
        ctx or make_domain_context(),
        time_plan_ref_id=EntityId("1"),
        kind=_FINISH,
        feasability=_MUST,
        **{field: EntityId("7")},
    )


@pytest.mark.parametrize(
    ("maker", "field", "the_type", "label", "target"),
    _MAKERS,
    ids=[label for _, _, _, label, _ in _MAKERS],
)
def test_an_activity_aims_at_one_thing_and_knows_what_it_is(
    maker: _Maker,
    field: str,
    the_type: str,
    label: str,
    target: TimePlanActivityTarget,
) -> None:
    """Named after what it works on, in the plan it is part of."""
    activity = _make(maker, field)

    assert activity.time_plan.ref_id == EntityId("1")
    assert activity.target == EntityLink.std(the_type, EntityId("7"))
    assert activity.target_ref_id == EntityId("7")
    assert str(activity.name) == f"Work on {label} 7"
    assert activity.kind == _FINISH
    assert activity.feasability == _MUST
    assert activity.target_kind == target
    checks = {
        TimePlanActivityTarget.INBOX_TASK: activity.is_target_inbox_task,
        TimePlanActivityTarget.TODO_TASK: activity.is_target_todo_task,
        TimePlanActivityTarget.HABIT: activity.is_target_habit,
        TimePlanActivityTarget.HABIT_STACK: activity.is_target_habit_stack,
        TimePlanActivityTarget.CHORE: activity.is_target_chore,
        TimePlanActivityTarget.CHORE_STACK: activity.is_target_chore_stack,
        TimePlanActivityTarget.BIG_PLAN: activity.is_target_big_plan,
    }
    assert [kind for kind, is_it in checks.items() if is_it] == [target]


def test_an_activity_is_copied_from_another_plan() -> None:
    """With its name, target, kind and feasability."""
    original = _make(TimePlanActivity.new_activity_for_habit, "habit_ref_id")

    copied = TimePlanActivity.new_activity_from_existing(
        make_domain_context(),
        time_plan_ref_id=EntityId("2"),
        existing_activity_name=original.name,
        existing_activity_target=original.target,
        existing_activity_kind=TimePlanActivityKind.MAKE_PROGRESS,
        existing_activity_feasability=TimePlanActivityFeasability.STRETCH,
    )

    assert copied.time_plan.ref_id == EntityId("2")
    assert copied.name == original.name
    assert copied.target == original.target
    assert copied.kind == TimePlanActivityKind.MAKE_PROGRESS
    assert copied.feasability == TimePlanActivityFeasability.STRETCH


def test_an_activity_of_an_unknown_target_has_no_kind() -> None:
    """It is a mistake to ask."""
    activity = TimePlanActivity.new_activity_from_existing(
        make_domain_context(),
        time_plan_ref_id=EntityId("2"),
        existing_activity_name=EntityName("Odd"),
        existing_activity_target=EntityLink.std("Metric", EntityId("7")),
        existing_activity_kind=_FINISH,
        existing_activity_feasability=_MUST,
    )

    with pytest.raises(Exception, match="Unknown target type"):
        _ = activity.target_kind


def test_an_update_changes_the_kind_and_feasability_asked() -> None:
    """Each on its own."""
    activity = _make(TimePlanActivity.new_activity_for_chore, "chore_ref_id")

    rekinded = activity.update(
        make_domain_context(),
        kind=UpdateAction.change_to(TimePlanActivityKind.MAKE_PROGRESS),
        feasability=UpdateAction.do_nothing(),
    )
    stretched = activity.update(
        make_domain_context(),
        kind=UpdateAction.do_nothing(),
        feasability=UpdateAction.change_to(TimePlanActivityFeasability.STRETCH),
    )

    assert rekinded.kind == TimePlanActivityKind.MAKE_PROGRESS
    assert rekinded.feasability == _MUST
    assert stretched.kind == _FINISH
    assert stretched.feasability == TimePlanActivityFeasability.STRETCH
    assert stretched.target == activity.target
