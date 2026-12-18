"""Builders for chores: valid ones, with what a test cares about given."""

from typing import Any

from jupiter.core.apps.chores.name import ChoreName
from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.chores.use_case.create import ChoreCreateArgs
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_gen_params import RecurringTaskGenParams
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.scheduling_params import build_scheduling_params
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


def chore_create_args(**overrides: Any) -> ChoreCreateArgs:
    """A weekly chore with nothing optional set, unless told otherwise."""
    fields: dict[str, Any] = {
        "name": ChoreName("Water the plants"),
        "period": RecurringTaskPeriod.WEEKLY,
        "aspect_ref_id": None,
        "chapter_ref_id": None,
        "goal_ref_id": None,
        "time_plan_ref_id": None,
        "time_plan_activity_kind": None,
        "time_plan_activity_feasability": None,
        "is_key": False,
        "eisen": Eisen.REGULAR,
        "difficulty": Difficulty.EASY,
        "actionable_from_day": None,
        "actionable_from_month": None,
        "due_at_day": None,
        "due_at_month": None,
        "must_do": False,
        "skip_rule": None,
        "start_at_date": None,
        "end_at_date": None,
        "stack_ref_id": None,
        "schedulability": None,
        "scheduling_event_duration_mins": None,
        "scheduling_event_count": None,
    }
    fields.update(overrides)
    return ChoreCreateArgs(**fields)


def chore_gen_params(period: RecurringTaskPeriod) -> RecurringTaskGenParams:
    """Generation parameters for a period, with nothing optional set."""
    return RecurringTaskGenParams(
        period=period,
        eisen=Eisen.REGULAR,
        difficulty=Difficulty.EASY,
        actionable_from_day=None,
        actionable_from_month=None,
        due_at_day=None,
        due_at_month=None,
        skip_rule=None,
    )


def new_chore(**overrides: Any) -> Chore:
    """A weekly chore, as `Chore.new_chore` makes it at the tests' time."""
    fields: dict[str, Any] = {
        "chore_collection_ref_id": EntityId("1"),
        "aspect_ref_id": EntityId("2"),
        "chapter_ref_id": None,
        "goal_ref_id": None,
        "stack_ref_id": None,
        "name": ChoreName("Water the plants"),
        "is_key": False,
        "gen_params": chore_gen_params(RecurringTaskPeriod.WEEKLY),
        "scheduling_params": build_scheduling_params(None, None, None, Difficulty.EASY),
        "start_at_date": None,
        "end_at_date": None,
        "suspended": False,
        "must_do": False,
    }
    fields.update(overrides)
    return Chore.new_chore(make_domain_context(), **fields)


def update_chore(chore: Chore, **changes: Any) -> Chore:
    """Update a chore, changing only what is given."""
    actions: dict[str, UpdateAction[Any]] = {
        name: UpdateAction.do_nothing()
        for name in (
            "name",
            "aspect_ref_id",
            "chapter_ref_id",
            "goal_ref_id",
            "stack_ref_id",
            "is_key",
            "gen_params",
            "scheduling_params",
            "must_do",
            "start_at_date",
            "end_at_date",
            "suspended",
        )
    }
    for name, value in changes.items():
        actions[name] = UpdateAction.change_to(value)
    return chore.update(make_domain_context(), **actions)
