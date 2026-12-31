"""Tests for the time plan settings of a workspace."""

from typing import Any

import pytest
from jupiter.core.apps.time_plans.domain import TimePlanDomain
from jupiter.core.apps.time_plans.generation_approach import TimePlanGenerationApproach
from jupiter.core.apps.time_plans.root import TimePlan
from jupiter.core.apps.time_plans.sub.question.root import TimePlanQuestion
from jupiter.core.apps.time_plans.testing.builders import (
    a_question,
    a_time_plan,
    the_time_plan_domain,
)
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.scheduling_params import SchedulingParams
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction

_BOTH = TimePlanGenerationApproach.BOTH_PLAN_AND_TASK
_ONLY = TimePlanGenerationApproach.ONLY_PLAN
_NONE = TimePlanGenerationApproach.NONE
_WEEKLY = RecurringTaskPeriod.WEEKLY


def _new(**overrides: Any) -> TimePlanDomain:
    fields: dict[str, Any] = {
        "workspace_ref_id": EntityId("1"),
        "periods": {_WEEKLY},
        "generation_approach": _BOTH,
        "generation_in_advance_days": {_WEEKLY: 3},
        "planning_task_eisen": Eisen.IMPORTANT,
        "planning_task_difficulty": Difficulty.MEDIUM,
        "planning_task_scheduling_params": SchedulingParams.not_schedulable(),
        "include_aspects_in_note": False,
        "include_goals_in_note": False,
    }
    fields.update(overrides)
    return TimePlanDomain.new_time_plan_domain(make_domain_context(), **fields)


def _update(domain: TimePlanDomain, **changes: Any) -> TimePlanDomain:
    actions: dict[str, UpdateAction[Any]] = {
        field: (
            UpdateAction.change_to(changes[field])
            if field in changes
            else UpdateAction.do_nothing()
        )
        for field in (
            "periods",
            "generation_approach",
            "generation_in_advance_days",
            "planning_task_eisen",
            "planning_task_difficulty",
            "planning_task_scheduling_params",
            "include_aspects_in_note",
            "include_goals_in_note",
        )
    }
    return domain.update(make_domain_context(), **actions)


def test_time_plans_with_a_planning_task_are_made_ahead() -> None:
    """The planning task is a daily one, with the eisen and difficulty given."""
    domain = _new()

    assert domain.workspace.ref_id == EntityId("1")
    assert domain.generation_in_advance_days == {_WEEKLY: 3}
    assert domain.planning_task_gen_params is not None
    assert domain.planning_task_gen_params.period == RecurringTaskPeriod.DAILY
    assert domain.planning_task_gen_params.eisen == Eisen.IMPORTANT
    assert domain.planning_task_gen_params.difficulty == Difficulty.MEDIUM
    assert domain.order_of_questions == {}


def test_time_plans_alone_are_made_ahead_too() -> None:
    """As many days as asked, as when the approach is changed to it later.

    They used to be dropped, and generating the plans then failed.
    """
    domain = _new(
        generation_approach=_ONLY,
        planning_task_eisen=None,
        planning_task_difficulty=None,
    )

    assert domain.generation_in_advance_days == {_WEEKLY: 3}
    assert domain.planning_task_gen_params is None
    assert _update(
        _new(),
        generation_approach=_ONLY,
        planning_task_eisen=None,
        planning_task_difficulty=None,
    ).generation_in_advance_days == {_WEEKLY: 3}


def test_nothing_made_takes_nothing_ahead() -> None:
    """And no planning task."""
    domain = _new(
        generation_approach=_NONE,
        generation_in_advance_days={},
        planning_task_eisen=None,
        planning_task_difficulty=None,
    )

    assert domain.generation_in_advance_days == {}
    assert domain.planning_task_gen_params is None


@pytest.mark.parametrize(
    ("approach", "fields", "message"),
    [
        (_NONE, {"generation_in_advance_days": {_WEEKLY: 3}}, "in advance days cannot"),
        (
            _NONE,
            {"generation_in_advance_days": {}, "planning_task_difficulty": None},
            "eisen cannot be set if generation approach is NONE",
        ),
        (
            _NONE,
            {"generation_in_advance_days": {}, "planning_task_eisen": None},
            "difficulty cannot be set if generation approach is NONE",
        ),
        (
            _ONLY,
            {"generation_in_advance_days": {}},
            "Each period needs its days in advance",
        ),
        (
            _ONLY,
            {"planning_task_difficulty": None},
            "eisen cannot be set if generation approach is ONLY_PLAN",
        ),
        (
            _ONLY,
            {"planning_task_eisen": None},
            "difficulty cannot be set if generation approach is ONLY_PLAN",
        ),
        (
            _BOTH,
            {"generation_in_advance_days": {}},
            "Each period needs its days in advance",
        ),
        (
            _BOTH,
            {"planning_task_eisen": None},
            "eisen must be set if generation approach is BOTH_PLAN_AND_TASK",
        ),
        (
            _BOTH,
            {"planning_task_difficulty": None},
            "difficulty must be set if generation approach is BOTH_PLAN_AND_TASK",
        ),
    ],
)
def test_an_approach_takes_only_what_it_uses(
    approach: TimePlanGenerationApproach, fields: dict[str, Any], message: str
) -> None:
    """Days ahead for the periods made, and a planning task's looks only with one."""
    with pytest.raises(InputValidationError, match=message):
        _new(generation_approach=approach, **fields)
    with pytest.raises(InputValidationError, match=message):
        _update(_new(), generation_approach=approach, **fields)


@pytest.mark.parametrize(
    ("period", "fine", "too_many"),
    [
        (RecurringTaskPeriod.DAILY, 1, 2),
        (RecurringTaskPeriod.WEEKLY, 7, 8),
        (RecurringTaskPeriod.MONTHLY, 30, 31),
        (RecurringTaskPeriod.QUARTERLY, 90, 91),
        (RecurringTaskPeriod.YEARLY, 365, 366),
    ],
)
def test_days_ahead_are_bounded_by_the_period(
    period: RecurringTaskPeriod, fine: int, too_many: int
) -> None:
    """At least one, and no more than the period holds."""
    made = _new(periods={period}, generation_in_advance_days={period: fine})

    assert made.generation_in_advance_days == {period: fine}
    for wrong in (too_many, 0, -1):
        with pytest.raises(InputValidationError, match="must be"):
            _new(periods={period}, generation_in_advance_days={period: wrong})


def test_an_update_changes_only_what_is_asked() -> None:
    """And a planning task's looks are kept when not given."""
    domain = _new()

    updated = _update(
        domain,
        periods={_WEEKLY, RecurringTaskPeriod.MONTHLY},
        generation_in_advance_days={_WEEKLY: 2, RecurringTaskPeriod.MONTHLY: 5},
        include_goals_in_note=True,
    )

    assert updated.periods == {_WEEKLY, RecurringTaskPeriod.MONTHLY}
    assert updated.generation_in_advance_days[RecurringTaskPeriod.MONTHLY] == 5
    assert updated.planning_task_gen_params == domain.planning_task_gen_params
    assert updated.include_goals_in_note
    assert not updated.include_aspects_in_note
    turned_off = _update(
        updated,
        generation_approach=_NONE,
        generation_in_advance_days={},
        planning_task_eisen=None,
        planning_task_difficulty=None,
    )
    assert turned_off.planning_task_gen_params is None
    with pytest.raises(InputValidationError, match="eisen must be set"):
        _update(
            turned_off,
            generation_approach=_BOTH,
            generation_in_advance_days={_WEEKLY: 2, RecurringTaskPeriod.MONTHLY: 5},
        )


def test_questions_are_kept_in_order_for_each_period() -> None:
    """Added at the end, taken out, or put in a new order."""
    domain = _new()

    domain = domain.add_question(make_domain_context(), _WEEKLY, EntityId("7"))
    domain = domain.add_question(make_domain_context(), _WEEKLY, EntityId("8"))
    domain = domain.add_question(
        make_domain_context(), RecurringTaskPeriod.DAILY, EntityId("9")
    )
    reordered = domain.reorder_questions(
        make_domain_context(), _WEEKLY, [EntityId("8"), EntityId("7")]
    )
    removed = reordered.remove_question(make_domain_context(), _WEEKLY, EntityId("8"))
    from_nothing = _new().remove_question(make_domain_context(), _WEEKLY, EntityId("8"))

    assert domain.order_of_questions[_WEEKLY] == [EntityId("7"), EntityId("8")]
    assert reordered.order_of_questions[_WEEKLY] == [EntityId("8"), EntityId("7")]
    assert removed.order_of_questions == {
        _WEEKLY: [EntityId("7")],
        RecurringTaskPeriod.DAILY: [EntityId("9")],
    }
    assert from_nothing.order_of_questions == {_WEEKLY: []}


async def test_each_workspace_has_one_holding_its_time_plans_and_questions(
    world: World,
) -> None:
    """It is made with the workspace, and time plans and their questions go in it."""
    time_plan = await a_time_plan(world)
    question = await a_question(world)

    domain = await the_time_plan_domain(world)
    async with world.uow() as uow:
        time_plans = await uow.get_for(TimePlan).find_all(domain.ref_id)
        questions = await uow.get_for(TimePlanQuestion).find_all(domain.ref_id)

    assert [found.ref_id for found in time_plans] == [time_plan.ref_id]
    assert [found.ref_id for found in questions] == [question.ref_id]
    assert domain.order_of_questions == {_WEEKLY: [question.ref_id]}
