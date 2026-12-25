"""Builders for habits, their stacks and their streaks: valid ones, with what a test cares about given."""

from typing import Any

from jupiter.core.apps.habits.streak_mark import (
    HabitStreakMark,
    HabitStreakMarkRepository,
)
from jupiter.core.apps.habits.sub.habit.name import HabitName
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.habit.use_case.create import (
    HabitCreateArgs,
    HabitCreateUseCase,
)
from jupiter.core.apps.habits.sub.stack.name import HabitStackName
from jupiter.core.apps.habits.sub.stack.root import HabitStack
from jupiter.core.apps.habits.sub.stack.use_case.create import (
    HabitStackCreateArgs,
    HabitStackCreateUseCase,
)
from jupiter.core.apps.habits.sub.streak_inactive_period.root import (
    HabitStreakInactivePeriod,
)
from jupiter.core.apps.habits.sub.streak_inactive_period.use_case.create import (
    HabitStreakInactivePeriodCreateArgs,
    HabitStreakInactivePeriodCreateUseCase,
)
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.apps.time_plans.use_case.associate_with_habit_stacks import (
    TimePlanAssociateWithHabitStacksArgs,
    TimePlanAssociateWithHabitStacksUseCase,
)
from jupiter.core.apps.time_plans.use_case.associate_with_habits import (
    TimePlanAssociateWithHabitsArgs,
    TimePlanAssociateWithHabitsUseCase,
)
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_gen_params import RecurringTaskGenParams
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.scheduling_params import build_scheduling_params
from jupiter.core.common.sub.inbox_tasks.root import InboxTask, InboxTaskRepository
from jupiter.core.common.sub.time_events.sub.in_day_block.root import (
    TimeEventInDayBlock,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.use_case.create_for_habit import (
    TimeEventInDayBlockCreateForHabitArgs,
    TimeEventInDayBlockCreateForHabitUseCase,
)
from jupiter.core.common.time_in_day import TimeInDay
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.update_action import UpdateAction


def habit_create_args(**overrides: Any) -> HabitCreateArgs:
    """A weekly habit with nothing optional set, unless told otherwise."""
    fields: dict[str, Any] = {
        "name": HabitName("Read a book"),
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
        "skip_rule": None,
        "repeats_strategy": None,
        "repeats_in_period_count": None,
        "stack_ref_id": None,
        "schedulability": None,
        "scheduling_event_duration_mins": None,
        "scheduling_event_count": None,
    }
    fields.update(overrides)
    return HabitCreateArgs(**fields)


def habit_gen_params(period: RecurringTaskPeriod) -> RecurringTaskGenParams:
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


def new_habit(**overrides: Any) -> Habit:
    """A weekly habit, as `Habit.new_habit` makes it at the tests' time."""
    fields: dict[str, Any] = {
        "habit_collection_ref_id": EntityId("1"),
        "aspect_ref_id": EntityId("2"),
        "chapter_ref_id": None,
        "goal_ref_id": None,
        "stack_ref_id": None,
        "name": HabitName("Read a book"),
        "is_key": False,
        "gen_params": habit_gen_params(RecurringTaskPeriod.WEEKLY),
        "scheduling_params": build_scheduling_params(None, None, None, Difficulty.EASY),
        "suspended": False,
        "repeats_strategy": None,
        "repeats_in_period_count": None,
    }
    fields.update(overrides)
    return Habit.new_habit(make_domain_context(), **fields)


def update_habit(habit: Habit, **changes: Any) -> Habit:
    """Update a habit, changing only what is given."""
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
            "repeats_in_period_count",
            "repeats_strategy",
            "suspended",
        )
    }
    for name, value in changes.items():
        actions[name] = UpdateAction.change_to(value)
    return habit.update(make_domain_context(), **actions)


async def a_habit(
    world: World,
    name: str = "Read a book",
    *,
    as_user: EntityId | None = None,
    **overrides: Any,
) -> Habit:
    """A new weekly habit of a user, with its task for this week made."""
    result = await world.execute(
        HabitCreateUseCase,
        habit_create_args(name=HabitName(name), **overrides),
        as_user=as_user,
    )
    return result.new_habit


def habit_stack_create_args(
    name: str = "Morning routine", **overrides: Any
) -> HabitStackCreateArgs:
    """A weekly stack with no habits and nothing optional set, unless told otherwise."""
    fields: dict[str, Any] = {
        "name": HabitStackName(name),
        "period": RecurringTaskPeriod.WEEKLY,
        "habit_ref_ids": [],
        "aspect_ref_id": None,
        "chapter_ref_id": None,
        "goal_ref_id": None,
    }
    fields.update(overrides)
    return HabitStackCreateArgs(**fields)


async def a_habit_stack(
    world: World,
    name: str = "Morning routine",
    *habits: Habit,
    as_user: EntityId | None = None,
    **overrides: Any,
) -> HabitStack:
    """A new weekly stack of a user, of the habits given."""
    result = await world.execute(
        HabitStackCreateUseCase,
        habit_stack_create_args(
            name, habit_ref_ids=[h.ref_id for h in habits], **overrides
        ),
        as_user=as_user,
    )
    return result.new_habit_stack


def habit_link(habit: Habit) -> EntityLink:
    """The link to a habit, what hangs off it is owned by."""
    return EntityLink.std(NamedEntityTag.HABIT.value, habit.ref_id)


def habit_stack_link(habit_stack: HabitStack) -> EntityLink:
    """The link to a habit stack, what hangs off it is owned by."""
    return EntityLink.std(NamedEntityTag.HABIT_STACK.value, habit_stack.ref_id)


async def a_habit_time_block(
    world: World, habit: Habit, *, as_user: EntityId | None = None
) -> None:
    """An hour put aside for a habit, in the morning of the tests' day."""
    await world.execute(
        TimeEventInDayBlockCreateForHabitUseCase,
        TimeEventInDayBlockCreateForHabitArgs(
            habit_ref_id=habit.ref_id,
            start_date=world.time.get_current_date(),
            start_time_in_day=TimeInDay.from_parts(7, 0),
            duration_mins=60,
            buffer_before_mins=None,
            buffer_after_mins=None,
        ),
        as_user=as_user,
    )


async def an_inactive_period(
    world: World,
    habit: Habit,
    start_date: ADate,
    end_date: ADate,
    name: str = "Sick",
    *,
    as_user: EntityId | None = None,
) -> HabitStreakInactivePeriod:
    """A stretch of a habit's streak that does not count."""
    result = await world.execute(
        HabitStreakInactivePeriodCreateUseCase,
        HabitStreakInactivePeriodCreateArgs(
            habit_ref_id=habit.ref_id,
            name=EntityName(name),
            start_date=start_date,
            end_date=end_date,
        ),
        as_user=as_user,
    )
    return result.new_period


async def plan_habits(
    world: World,
    time_plan_ref_id: EntityId,
    *habits: Habit,
    as_user: EntityId | None = None,
) -> None:
    """Put habits in a time plan, as things to finish."""
    await world.execute(
        TimePlanAssociateWithHabitsUseCase,
        TimePlanAssociateWithHabitsArgs(
            ref_id=time_plan_ref_id,
            habit_ref_ids=[h.ref_id for h in habits],
            kind=TimePlanActivityKind.FINISH,
            feasability=TimePlanActivityFeasability.MUST_DO,
        ),
        as_user=as_user,
    )


async def plan_habit_stacks(
    world: World,
    time_plan_ref_id: EntityId,
    *habit_stacks: HabitStack,
    as_user: EntityId | None = None,
) -> None:
    """Put habit stacks in a time plan, as things to finish."""
    await world.execute(
        TimePlanAssociateWithHabitStacksUseCase,
        TimePlanAssociateWithHabitStacksArgs(
            ref_id=time_plan_ref_id,
            habit_stack_ref_ids=[s.ref_id for s in habit_stacks],
            kind=TimePlanActivityKind.FINISH,
            feasability=TimePlanActivityFeasability.MUST_DO,
        ),
        as_user=as_user,
    )


async def tasks_of(world: World, habit: Habit) -> list[InboxTask]:
    """The inbox tasks of a habit, archived ones too, newest first."""
    async with world.uow() as uow:
        return await uow.get(InboxTaskRepository).find_all_for_owner_created_desc(
            owner=habit_link(habit), allow_archived=True
        )


async def streak_marks_of(world: World, habit: Habit) -> list[HabitStreakMark]:
    """All the streak marks of a habit, oldest first."""
    async with world.uow() as uow:
        marks = await uow.get(HabitStreakMarkRepository).find_all(habit.ref_id)
    return sorted(marks, key=lambda mark: mark.date)


async def inactive_periods_of(
    world: World, habit: Habit
) -> list[HabitStreakInactivePeriod]:
    """The inactive periods of a habit, archived ones too."""
    async with world.uow() as uow:
        return await uow.get_for(HabitStreakInactivePeriod).find_all_generic(
            parent_ref_id=habit.ref_id, allow_archived=True
        )


async def what_else_hangs_off(world: World, owner: EntityLink) -> dict[str, list[bool]]:
    """Whether a habit's or a stack's time blocks and activities are archived.

    The time blocks it owns and the time plan activities that point at it,
    removed ones left out.
    """
    async with world.uow() as uow:
        time_blocks = await uow.get_for(TimeEventInDayBlock).find_all_generic(
            parent_ref_id=None, allow_archived=True, owner=owner
        )
        activities = await uow.get_for(TimePlanActivity).find_all_generic(
            parent_ref_id=None, allow_archived=True, target=owner
        )
    return {
        "time_blocks": [it.archived for it in time_blocks],
        "time_plan_activities": [it.archived for it in activities],
    }


async def load_habit(world: World, habit: Habit) -> Habit:
    """A habit as it is stored now, archived or not."""
    async with world.uow() as uow:
        return await uow.get_for(Habit).load_by_id(habit.ref_id, allow_archived=True)


async def load_habit_stack(world: World, habit_stack: HabitStack) -> HabitStack:
    """A habit stack as it is stored now, archived or not."""
    async with world.uow() as uow:
        return await uow.get_for(HabitStack).load_by_id(
            habit_stack.ref_id, allow_archived=True
        )
