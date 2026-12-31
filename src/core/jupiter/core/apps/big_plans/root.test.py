"""Tests for a big plan."""

from typing import Any

import pytest
from jupiter.core.apps.big_plans.name import BigPlanName
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.scheduling_params import SchedulingParams
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME
from jupiter.framework.update_action import UpdateAction

_LATER = DEFAULT_TEST_TIME.add_minutes(30)


def _a_big_plan(
    status: BigPlanStatus = BigPlanStatus.NOT_STARTED,
    actionable_date: ADate | None = None,
    due_date: ADate | None = None,
    dependency_ref_ids: list[EntityId] | None = None,
) -> BigPlan:
    big_plan = BigPlan.new_big_plan(
        make_domain_context(),
        big_plan_collection_ref_id=EntityId("1"),
        aspect_ref_id=EntityId("2"),
        chapter_ref_id=None,
        goal_ref_id=None,
        name=BigPlanName("Move house"),
        status=status,
        is_key=False,
        eisen=Eisen.REGULAR,
        difficulty=Difficulty.EASY,
        actionable_date=actionable_date,
        due_date=due_date,
        scheduling_params=SchedulingParams.not_schedulable(),
        dependency_ref_ids=dependency_ref_ids or [],
    )
    # As the repository would, so it can be told apart from its dependencies.
    return big_plan.assign_ref_id(EntityId("10"))


def _update(big_plan: BigPlan, **changes: UpdateAction[Any]) -> BigPlan:
    fields: dict[str, UpdateAction[Any]] = {
        "name": UpdateAction.do_nothing(),
        "status": UpdateAction.do_nothing(),
        "aspect_ref_id": UpdateAction.do_nothing(),
        "chapter_ref_id": UpdateAction.do_nothing(),
        "goal_ref_id": UpdateAction.do_nothing(),
        "is_key": UpdateAction.do_nothing(),
        "eisen": UpdateAction.do_nothing(),
        "difficulty": UpdateAction.do_nothing(),
        "actionable_date": UpdateAction.do_nothing(),
        "due_date": UpdateAction.do_nothing(),
        "scheduling_params": UpdateAction.do_nothing(),
        "dependency_ref_ids": UpdateAction.do_nothing(),
    }
    fields.update(changes)
    return big_plan.update(make_domain_context(_LATER), **fields)


def test_a_new_big_plan_is_what_it_was_made_of() -> None:
    """In its collection and aspect, not yet started."""
    big_plan = _a_big_plan()

    assert big_plan.big_plan_collection.ref_id == EntityId("1")
    assert big_plan.aspect_ref_id == EntityId("2")
    assert big_plan.name == BigPlanName("Move house")
    assert big_plan.status == BigPlanStatus.NOT_STARTED
    assert big_plan.working_time is None
    assert big_plan.completed_time is None
    assert big_plan.dependency_ref_ids == []


@pytest.mark.parametrize(
    ("status", "working", "completed"),
    [
        (BigPlanStatus.IN_PROGRESS, True, False),
        (BigPlanStatus.BLOCKED, True, False),
        (BigPlanStatus.DONE, True, True),
        (BigPlanStatus.NOT_DONE, True, True),
    ],
)
def test_a_big_plan_made_under_way_is_timed_from_then(
    status: BigPlanStatus, working: bool, completed: bool
) -> None:
    """A done one was also worked on."""
    big_plan = _a_big_plan(status)

    assert (big_plan.working_time == DEFAULT_TEST_TIME) is working
    assert (big_plan.completed_time == DEFAULT_TEST_TIME) is completed


def test_a_big_plan_is_actionable_no_later_than_it_is_due() -> None:
    """The same day will do."""
    _a_big_plan(
        actionable_date=ADate.from_str("2026-07-01"),
        due_date=ADate.from_str("2026-07-01"),
    )

    with pytest.raises(InputValidationError, match="should be before the due date"):
        _a_big_plan(
            actionable_date=ADate.from_str("2026-07-02"),
            due_date=ADate.from_str("2026-07-01"),
        )


def test_a_big_plan_depends_on_another_only_once() -> None:
    """Repeats are dropped, the order kept."""
    big_plan = _a_big_plan(
        dependency_ref_ids=[EntityId("3"), EntityId("4"), EntityId("3")]
    )

    assert big_plan.dependency_ref_ids == [EntityId("3"), EntityId("4")]


def test_a_big_plan_cannot_come_to_depend_on_itself() -> None:
    """Once it has an id to point at."""
    big_plan = _a_big_plan()

    with pytest.raises(InputValidationError, match="cannot depend on itself"):
        _update(big_plan, dependency_ref_ids=UpdateAction.change_to([EntityId("10")]))


def test_an_update_changes_only_what_it_names() -> None:
    """The rest stays as it was."""
    big_plan = _a_big_plan(due_date=ADate.from_str("2026-07-10"))

    updated = _update(
        big_plan,
        name=UpdateAction.change_to(BigPlanName("Move flat")),
        is_key=UpdateAction.change_to(True),
        dependency_ref_ids=UpdateAction.change_to([EntityId("3"), EntityId("3")]),
    )

    assert updated.name == BigPlanName("Move flat")
    assert updated.is_key is True
    assert updated.dependency_ref_ids == [EntityId("3")]
    assert updated.due_date == ADate.from_str("2026-07-10")
    assert updated.status == BigPlanStatus.NOT_STARTED


def test_an_update_keeps_the_dates_in_order() -> None:
    """Against the date it does not change, too."""
    big_plan = _a_big_plan(due_date=ADate.from_str("2026-07-10"))

    with pytest.raises(InputValidationError, match="should be before the due date"):
        _update(
            big_plan,
            actionable_date=UpdateAction.change_to(ADate.from_str("2026-07-11")),
        )


def test_starting_a_big_plan_times_the_start() -> None:
    """At the time of the update."""
    big_plan = _a_big_plan()

    started = _update(
        big_plan, status=UpdateAction.change_to(BigPlanStatus.IN_PROGRESS)
    )

    assert started.working_time == _LATER
    assert started.completed_time is None
    assert started.is_working is True
    assert started.is_working_or_more is True
    assert started.is_completed is False


def test_finishing_a_big_plan_times_the_end_and_keeps_the_start() -> None:
    """It was worked on from when it started."""
    big_plan = _a_big_plan(BigPlanStatus.IN_PROGRESS)

    done = _update(big_plan, status=UpdateAction.change_to(BigPlanStatus.DONE))

    assert done.working_time == DEFAULT_TEST_TIME
    assert done.completed_time == _LATER
    assert done.is_completed is True
    assert done.is_working is False


def test_reopening_a_big_plan_forgets_when_it_was_finished() -> None:
    """But not when it was started."""
    big_plan = _a_big_plan(BigPlanStatus.DONE)

    reopened = _update(big_plan, status=UpdateAction.change_to(BigPlanStatus.BLOCKED))

    assert reopened.working_time == DEFAULT_TEST_TIME
    assert reopened.completed_time is None


def test_putting_a_big_plan_back_forgets_it_was_started() -> None:
    """And that it was finished."""
    big_plan = _a_big_plan(BigPlanStatus.DONE)

    back = _update(big_plan, status=UpdateAction.change_to(BigPlanStatus.NOT_STARTED))

    assert back.working_time is None
    assert back.completed_time is None


def test_moving_between_working_statuses_keeps_the_start() -> None:
    """Being blocked is still being worked on."""
    big_plan = _a_big_plan(BigPlanStatus.IN_PROGRESS)

    blocked = _update(big_plan, status=UpdateAction.change_to(BigPlanStatus.BLOCKED))

    assert blocked.working_time == DEFAULT_TEST_TIME


def test_a_time_plan_moves_both_dates_at_once() -> None:
    """In order."""
    big_plan = _a_big_plan(due_date=ADate.from_str("2026-07-10"))

    moved = big_plan.change_dates_via_time_plan(
        make_domain_context(_LATER),
        actionable_date=ADate.from_str("2026-08-01"),
        due_date=ADate.from_str("2026-08-31"),
    )

    assert moved.actionable_date == ADate.from_str("2026-08-01")
    assert moved.due_date == ADate.from_str("2026-08-31")
    with pytest.raises(InputValidationError):
        big_plan.change_dates_via_time_plan(
            make_domain_context(_LATER),
            actionable_date=ADate.from_str("2026-09-01"),
            due_date=ADate.from_str("2026-08-31"),
        )
