"""Builders for what the calendar shows, in a `World`.

The world's day is Monday 15 June 2026, so its week is 15 to 21 June.
"""

from dataclasses import dataclass
from typing import Any

from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.sub.milestones.use_case.create import (
    BigPlanMilestoneCreateArgs,
    BigPlanMilestoneCreateUseCase,
)
from jupiter.core.apps.calendar.service.load_for_date_and_period import (
    CalendarLoadForDateAndPeriodResult,
)
from jupiter.core.apps.calendar.use_case.load_for_date_and_period import (
    CalendarLoadForDateAndPeriodArgs,
    CalendarLoadForDateAndPeriodUseCase,
)
from jupiter.core.apps.prm.sub.person.sub.occasion.kind import OccasionKind
from jupiter.core.apps.prm.sub.person.sub.occasion.name import OccasionName
from jupiter.core.apps.prm.sub.person.sub.occasion.root import Occasion
from jupiter.core.apps.prm.sub.person.sub.occasion.use_case.create import (
    OccasionCreateArgs,
    OccasionCreateUseCase,
)
from jupiter.core.apps.prm.sub.person.use_case.create import (
    PersonCreateArgs,
    PersonCreateUseCase,
)
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.use_case.create import (
    TimePlanCreateArgs,
    TimePlanCreateUseCase,
)
from jupiter.core.apps.todo.testing.builders import a_todo
from jupiter.core.apps.vacations.sub.vacation.name import VacationName
from jupiter.core.apps.vacations.sub.vacation.use_case.create import (
    VacationCreateArgs,
    VacationCreateUseCase,
)
from jupiter.core.common.birthday import Birthday
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_big_plan, a_chore
from jupiter.core.common.sub.time_events.sub.full_days_block.root import (
    TimeEventFullDaysBlock,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.root import (
    TimeEventInDayBlock,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.use_case.create_for_big_plan import (
    TimeEventInDayBlockCreateForBigPlanArgs,
    TimeEventInDayBlockCreateForBigPlanUseCase,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.use_case.create_for_chore import (
    TimeEventInDayBlockCreateForChoreArgs,
    TimeEventInDayBlockCreateForChoreUseCase,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.use_case.create_for_habit import (
    TimeEventInDayBlockCreateForHabitArgs,
    TimeEventInDayBlockCreateForHabitUseCase,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.use_case.create_for_time_plan_activity import (
    TimeEventInDayBlockCreateForTimePlanActivityArgs,
    TimeEventInDayBlockCreateForTimePlanActivityUseCase,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.use_case.create_for_todo_task import (
    TimeEventInDayBlockCreateForTodoTaskArgs,
    TimeEventInDayBlockCreateForTodoTaskUseCase,
)
from jupiter.core.common.sub.time_events.testing.builders import (
    a_habit,
    a_schedule_stream,
    an_event_full_days,
    an_event_in_day,
    time_event_domain_ref_id,
)
from jupiter.core.common.time_in_day import TimeInDay
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName

_BLOCK_USE_CASES: dict[str, tuple[Any, Any]] = {
    "big_plan_ref_id": (
        TimeEventInDayBlockCreateForBigPlanUseCase,
        TimeEventInDayBlockCreateForBigPlanArgs,
    ),
    "todo_task_ref_id": (
        TimeEventInDayBlockCreateForTodoTaskUseCase,
        TimeEventInDayBlockCreateForTodoTaskArgs,
    ),
    "habit_ref_id": (
        TimeEventInDayBlockCreateForHabitUseCase,
        TimeEventInDayBlockCreateForHabitArgs,
    ),
    "chore_ref_id": (
        TimeEventInDayBlockCreateForChoreUseCase,
        TimeEventInDayBlockCreateForChoreArgs,
    ),
    "time_plan_activity_ref_id": (
        TimeEventInDayBlockCreateForTimePlanActivityUseCase,
        TimeEventInDayBlockCreateForTimePlanActivityArgs,
    ),
}


async def calendar_of(
    world: World,
    right_now: str = "2026-06-15",
    period: RecurringTaskPeriod = RecurringTaskPeriod.WEEKLY,
    stats_subperiod: RecurringTaskPeriod | None = None,
    *,
    as_user: EntityId | None = None,
) -> CalendarLoadForDateAndPeriodResult:
    """The calendar a user sees for a period, the world's week by default."""
    return await world.execute(
        CalendarLoadForDateAndPeriodUseCase,
        CalendarLoadForDateAndPeriodArgs(
            right_now=ADate.from_str(right_now),
            period=period,
            stats_subperiod=stats_subperiod,
        ),
        as_user=as_user,
    )


async def a_block(
    world: World, owner_field: str, owner_ref_id: EntityId, start_date: str
) -> TimeEventInDayBlock:
    """An hour at 10 for something that can be put in the calendar.

    The owner is named by its field in the args, such as `habit_ref_id`.
    """
    use_case, args = _BLOCK_USE_CASES[owner_field]
    result = await world.execute(
        use_case,
        args(
            **{owner_field: owner_ref_id},
            start_date=ADate.from_str(start_date),
            start_time_in_day=TimeInDay.from_parts(10, 0),
            duration_mins=60,
            buffer_before_mins=None,
            buffer_after_mins=None,
        ),
    )
    block = result.new_time_event
    assert isinstance(block, TimeEventInDayBlock)
    return block


async def a_vacation(
    world: World, start_date: str = "2026-06-19", end_date: str = "2026-06-21"
) -> EntityId:
    """The id of a vacation, which is in the calendar from start to end."""
    result = await world.execute(
        VacationCreateUseCase,
        VacationCreateArgs(
            name=VacationName("Beach"),
            start_date=ADate.from_str(start_date),
            end_date=ADate.from_str(end_date),
        ),
    )
    return result.new_vacation.ref_id


async def a_milestone(
    world: World, big_plan: BigPlan, date: str = "2026-06-18"
) -> EntityId:
    """The id of a milestone of a big plan, which is in the calendar on its day."""
    result = await world.execute(
        BigPlanMilestoneCreateUseCase,
        BigPlanMilestoneCreateArgs(
            big_plan_ref_id=big_plan.ref_id,
            date=ADate.from_str(date),
            name=EntityName("Halfway"),
        ),
    )
    return result.new_big_plan_milestone.ref_id


async def a_birthday(world: World, date: str = "2026-06-17") -> Occasion:
    """Grace's birthday, put in the calendar on a day as the yearly run does."""
    person = await world.execute(
        PersonCreateUseCase,
        PersonCreateArgs(
            name=ContactName("Grace"),
            catch_up_period=None,
            catch_up_eisen=None,
            catch_up_difficulty=None,
            catch_up_actionable_from_day=None,
            catch_up_actionable_from_month=None,
            catch_up_due_at_day=None,
            catch_up_due_at_month=None,
            schedulability=None,
            scheduling_event_duration_mins=None,
            scheduling_event_count=None,
        ),
    )
    day = ADate.from_str(date)
    result = await world.execute(
        OccasionCreateUseCase,
        OccasionCreateArgs(
            person_ref_id=person.new_person.ref_id,
            kind=OccasionKind.BIRTHDAY,
            name=OccasionName("Birthday"),
            date=Birthday.build(day.day, day.month),
            schedulability=None,
            scheduling_event_duration_mins=None,
            scheduling_event_count=None,
        ),
    )
    async with world.uow() as uow:
        await uow.get_for(TimeEventFullDaysBlock).create(
            TimeEventFullDaysBlock.new_time_event_for_person_occasion(
                world.domain_context(),
                time_event_domain_ref_id=await time_event_domain_ref_id(world),
                occasion_ref_id=result.new_occasion.ref_id,
                occasion_date=day,
            )
        )
    return result.new_occasion


@dataclass(frozen=True)
class AFullWeek:
    """One of each thing the calendar shows, all in the world's week."""

    stream_ref_id: EntityId
    event_in_day_ref_id: EntityId
    event_full_days_ref_id: EntityId
    big_plan_ref_id: EntityId
    todo_task_ref_id: EntityId
    habit_ref_id: EntityId
    chore_ref_id: EntityId
    time_plan_activity_ref_id: EntityId
    occasion_ref_id: EntityId
    vacation_ref_id: EntityId
    milestone_ref_id: EntityId


async def a_full_week(world: World) -> AFullWeek:
    """A week with one of everything, on the days the comments say."""
    stream_ref_id = await a_schedule_stream(world)
    # Monday 15.
    event_in_day = await an_event_in_day(world, stream_ref_id, "2026-06-15")
    # Tuesday 16 and Wednesday 17.
    event_full_days = await an_event_full_days(world, stream_ref_id, "2026-06-16")
    big_plan = await a_big_plan(world)
    await a_block(world, "big_plan_ref_id", big_plan.ref_id, "2026-06-16")
    todo = await a_todo(world)
    await a_block(world, "todo_task_ref_id", todo.new_todo_task.ref_id, "2026-06-16")
    habit = await a_habit(world)
    await a_block(world, "habit_ref_id", habit.ref_id, "2026-06-17")
    chore = await a_chore(world)
    await a_block(world, "chore_ref_id", chore.ref_id, "2026-06-17")
    time_plan = await world.execute(
        TimePlanCreateUseCase,
        TimePlanCreateArgs(
            right_now=ADate.from_str("2026-06-15"), period=RecurringTaskPeriod.WEEKLY
        ),
    )
    planned = await a_todo(
        world,
        "Write the report",
        time_plan_ref_id=time_plan.new_time_plan.ref_id,
        time_plan_activity_kind=TimePlanActivityKind.FINISH,
        time_plan_activity_feasability=TimePlanActivityFeasability.MUST_DO,
    )
    assert planned.new_time_plan_activity is not None
    activity_ref_id = planned.new_time_plan_activity.ref_id
    await a_block(world, "time_plan_activity_ref_id", activity_ref_id, "2026-06-18")
    # Wednesday 17.
    occasion = await a_birthday(world)
    # Friday 19 to Sunday 21.
    vacation_ref_id = await a_vacation(world)
    # Thursday 18.
    milestone_ref_id = await a_milestone(world, big_plan)
    return AFullWeek(
        stream_ref_id=stream_ref_id,
        event_in_day_ref_id=event_in_day.new_schedule_event_in_day.ref_id,
        event_full_days_ref_id=event_full_days.new_schedule_event_full_days.ref_id,
        big_plan_ref_id=big_plan.ref_id,
        todo_task_ref_id=todo.new_todo_task.ref_id,
        habit_ref_id=habit.ref_id,
        chore_ref_id=chore.ref_id,
        time_plan_activity_ref_id=activity_ref_id,
        occasion_ref_id=occasion.ref_id,
        vacation_ref_id=vacation_ref_id,
        milestone_ref_id=milestone_ref_id,
    )
