"""Tests for the life plan of a workspace."""

from typing import Any

import pytest
from jupiter.core.apps.life_plan.eval_approach import LifePlanEvalApproach
from jupiter.core.apps.life_plan.partial_date import MAX_AGE
from jupiter.core.apps.life_plan.root import TIME_PLAN_MAX_LIFE_PLAN_LINKS, LifePlan
from jupiter.core.common.birth_year import BirthYear
from jupiter.core.common.birthday import Birthday
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.scheduling_params import SchedulingParams
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction

_MONTHLY = RecurringTaskPeriod.MONTHLY
_QUARTERLY = RecurringTaskPeriod.QUARTERLY
_YEARLY = RecurringTaskPeriod.YEARLY


def _life_plan() -> LifePlan:
    return LifePlan.new_life_plan(
        make_domain_context(),
        workspace_ref_id=EntityId("1"),
        birthday=Birthday.build(15, 6),
        birth_year=BirthYear.build(1990),
    )


def _evaluated(plan: LifePlan, **changes: Any) -> LifePlan:
    def action(field: str) -> UpdateAction[Any]:
        if field in changes:
            return UpdateAction.change_to(changes[field])
        return UpdateAction.do_nothing()

    return plan.update_eval_settings(
        make_domain_context(),
        eval_approach=action("eval_approach"),
        eval_periods=action("eval_periods"),
        eval_task_eisen=action("eval_task_eisen"),
        eval_task_difficulty=action("eval_task_difficulty"),
        eval_task_scheduling_params=action("eval_task_scheduling_params"),
        eval_task_generation_in_advance_days=action(
            "eval_task_generation_in_advance_days"
        ),
    )


def _with_tasks(plan: LifePlan, **changes: Any) -> LifePlan:
    settings: dict[str, Any] = {
        "eval_approach": LifePlanEvalApproach.TASK,
        "eval_periods": {_MONTHLY, _YEARLY},
        "eval_task_eisen": Eisen.IMPORTANT,
        "eval_task_difficulty": Difficulty.HARD,
        "eval_task_generation_in_advance_days": {_MONTHLY: 7, _YEARLY: 30},
    }
    settings.update(changes)
    return _evaluated(plan, **settings)


def test_a_new_life_plan_is_not_evaluated() -> None:
    """For a full life, with the usual number of links to time plans."""
    plan = _life_plan()

    assert plan.workspace.ref_id == EntityId("1")
    assert plan.max_age == MAX_AGE
    assert plan.time_plan_max_life_plan_links == TIME_PLAN_MAX_LIFE_PLAN_LINKS
    assert plan.eval_approach == LifePlanEvalApproach.NONE
    assert plan.eval_periods == set()
    assert plan.eval_task_gen_params is None
    assert plan.eval_task_scheduling_params == SchedulingParams.default()
    assert plan.eval_task_generation_in_advance_days == {}


def test_a_life_runs_from_the_birthday_for_the_whole_age() -> None:
    """A changed birthday moves both ends."""
    plan = _life_plan()

    moved = plan.update(
        make_domain_context(),
        birthday=UpdateAction.change_to(Birthday.build(1, 3)),
        birth_year=UpdateAction.change_to(BirthYear.build(1985)),
    )
    same = plan.update(
        make_domain_context(),
        birthday=UpdateAction.do_nothing(),
        birth_year=UpdateAction.do_nothing(),
    )

    assert plan.birthday_date == ADate.from_str("1990-06-15")
    assert plan.end_date == ADate.from_str("1990-06-15").add_years(MAX_AGE)
    assert moved.birthday_date == ADate.from_str("1985-03-01")
    assert moved.end_date == ADate.from_str("1985-03-01").add_years(MAX_AGE)
    assert same.birthday_date == plan.birthday_date


def test_with_tasks_an_eval_task_is_generated_daily() -> None:
    """With the eisen and difficulty asked for; switching off clears them."""
    plan = _with_tasks(_life_plan())

    assert plan.eval_approach == LifePlanEvalApproach.TASK
    assert plan.eval_periods == {_MONTHLY, _YEARLY}
    assert plan.eval_task_gen_params is not None
    assert plan.eval_task_gen_params.period == RecurringTaskPeriod.DAILY
    assert plan.eval_task_gen_params.eisen == Eisen.IMPORTANT
    assert plan.eval_task_gen_params.difficulty == Difficulty.HARD
    assert plan.eval_task_generation_in_advance_days == {_MONTHLY: 7, _YEARLY: 30}

    harder = _evaluated(plan, eval_task_eisen=Eisen.URGENT)
    assert harder.eval_task_gen_params is not None
    assert harder.eval_task_gen_params.eisen == Eisen.URGENT
    assert harder.eval_task_gen_params.difficulty == Difficulty.HARD

    off = _evaluated(
        plan,
        eval_approach=LifePlanEvalApproach.NONE,
        eval_periods=set(),
        eval_task_eisen=None,
        eval_task_difficulty=None,
        eval_task_generation_in_advance_days={},
    )
    assert off.eval_task_gen_params is None
    assert off.eval_periods == set()


@pytest.mark.parametrize(
    "changes",
    [
        {"eval_periods": {RecurringTaskPeriod.WEEKLY}},
        {"eval_periods": set(), "eval_task_generation_in_advance_days": {}},
        {"eval_periods": {_MONTHLY}},
        {"eval_task_eisen": None},
        {"eval_task_difficulty": None},
        {
            "eval_periods": {_MONTHLY, RecurringTaskPeriod.DAILY},
            "eval_task_generation_in_advance_days": {
                _MONTHLY: 7,
                RecurringTaskPeriod.DAILY: 1,
            },
        },
    ],
)
def test_tasks_need_allowed_periods_matching_days_eisen_and_difficulty(
    changes: dict[str, Any],
) -> None:
    """Each missing or out of place is refused."""
    with pytest.raises(InputValidationError):
        _with_tasks(_life_plan(), **changes)


@pytest.mark.parametrize(
    "changes",
    [
        {"eval_task_generation_in_advance_days": {_MONTHLY: 7}},
        {"eval_task_eisen": Eisen.IMPORTANT},
        {"eval_task_difficulty": Difficulty.HARD},
    ],
)
def test_without_tasks_nothing_about_tasks_is_set(changes: dict[str, Any]) -> None:
    """Neither days, eisen nor difficulty."""
    with pytest.raises(InputValidationError):
        _evaluated(_life_plan(), **changes)


@pytest.mark.parametrize(
    ("period", "days", "allowed"),
    [
        (_MONTHLY, 1, True),
        (_MONTHLY, 30, True),
        (_MONTHLY, 0, False),
        (_MONTHLY, 31, False),
        (_QUARTERLY, 90, True),
        (_QUARTERLY, 0, False),
        (_QUARTERLY, 91, False),
        (_YEARLY, 365, True),
        (_YEARLY, 0, False),
        (_YEARLY, 366, False),
    ],
)
def test_the_days_in_advance_are_bounded_by_the_period(
    period: RecurringTaskPeriod, days: int, allowed: bool
) -> None:
    """From one day to about the length of the period."""
    changes = {
        "eval_periods": {period},
        "eval_task_generation_in_advance_days": {period: days},
    }
    if allowed:
        plan = _with_tasks(_life_plan(), **changes)
        assert plan.eval_task_generation_in_advance_days == {period: days}
    else:
        with pytest.raises(InputValidationError):
            _with_tasks(_life_plan(), **changes)


def test_the_scheduling_params_change_on_their_own() -> None:
    """Whatever the approach."""
    params = SchedulingParams.default_for(Difficulty.HARD)

    plan = _evaluated(_life_plan(), eval_task_scheduling_params=params)

    assert plan.eval_task_scheduling_params == params
    assert plan.eval_approach == LifePlanEvalApproach.NONE
