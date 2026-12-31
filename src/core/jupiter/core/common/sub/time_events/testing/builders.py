"""Builders for time events, in a `World`."""

from jupiter.core.apps.chores.sub.stack.name import ChoreStackName
from jupiter.core.apps.chores.sub.stack.use_case.create import (
    ChoreStackCreateArgs,
    ChoreStackCreateUseCase,
)
from jupiter.core.apps.habits.sub.habit.name import HabitName
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.habit.use_case.create import (
    HabitCreateArgs,
    HabitCreateUseCase,
)
from jupiter.core.apps.habits.sub.stack.name import HabitStackName
from jupiter.core.apps.habits.sub.stack.use_case.create import (
    HabitStackCreateArgs,
    HabitStackCreateUseCase,
)
from jupiter.core.apps.schedule.sub.event_full_days.name import (
    ScheduleEventFullDaysName,
)
from jupiter.core.apps.schedule.sub.event_full_days.use_case.create import (
    ScheduleEventFullDaysCreateArgs,
    ScheduleEventFullDaysCreateResult,
    ScheduleEventFullDaysCreateUseCase,
)
from jupiter.core.apps.schedule.sub.event_in_day.name import ScheduleEventInDayName
from jupiter.core.apps.schedule.sub.event_in_day.use_case.create import (
    ScheduleEventInDayCreateArgs,
    ScheduleEventInDayCreateResult,
    ScheduleEventInDayCreateUseCase,
)
from jupiter.core.apps.schedule.sub.stream.color import ScheduleStreamColor
from jupiter.core.apps.schedule.sub.stream.name import ScheduleStreamName
from jupiter.core.apps.schedule.sub.stream.use_case.create_for_user import (
    ScheduleStreamCreateForUserArgs,
    ScheduleStreamCreateForUserUseCase,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_big_plan
from jupiter.core.common.sub.time_events.domain import TimeEventDomain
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
from jupiter.core.common.time_in_day import TimeInDay
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId


async def time_event_domain_ref_id(world: World) -> EntityId:
    """The id of the time events of the world's workspace."""
    async with world.uow() as uow:
        domain = await uow.get_for(TimeEventDomain).load_by_parent(
            world.workspace_ref_id
        )
    return domain.ref_id


async def store_big_plan_block(
    world: World,
    big_plan_ref_id: EntityId,
    start_date: str,
    *,
    archived: bool = False,
) -> TimeEventInDayBlock:
    """A block of an hour for a big plan, stored with no big plan behind it."""
    ctx = world.domain_context()
    async with world.uow() as uow:
        block = await uow.get_for(TimeEventInDayBlock).create(
            TimeEventInDayBlock.new_time_event_for_big_plan(
                ctx,
                time_event_domain_ref_id=await time_event_domain_ref_id(world),
                big_plan_ref_id=big_plan_ref_id,
                start_date=ADate.from_str(start_date),
                start_time_in_day=TimeInDay.from_parts(9, 0),
                duration_mins=60,
                buffer_before_mins=None,
                buffer_after_mins=None,
            )
        )
        if archived:
            block = await uow.get_for(TimeEventInDayBlock).save(
                block.mark_archived(ctx, JupiterArchivalReason.USER)
            )
    return block


async def store_vacation_block(
    world: World,
    vacation_ref_id: EntityId,
    start_date: str,
    end_date: str,
    *,
    archived: bool = False,
) -> TimeEventFullDaysBlock:
    """A block of days for a vacation, stored with no vacation behind it."""
    ctx = world.domain_context()
    async with world.uow() as uow:
        block = await uow.get_for(TimeEventFullDaysBlock).create(
            TimeEventFullDaysBlock.new_time_event_for_vacation(
                ctx,
                time_event_domain_ref_id=await time_event_domain_ref_id(world),
                vacation_ref_id=vacation_ref_id,
                start_date=ADate.from_str(start_date),
                end_date=ADate.from_str(end_date),
            )
        )
        if archived:
            block = await uow.get_for(TimeEventFullDaysBlock).save(
                block.mark_archived(ctx, JupiterArchivalReason.USER)
            )
    return block


async def a_schedule_stream(
    world: World, *, as_user: EntityId | None = None
) -> EntityId:
    """The id of a new schedule stream of a user."""
    result = await world.execute(
        ScheduleStreamCreateForUserUseCase,
        ScheduleStreamCreateForUserArgs(
            name=ScheduleStreamName("Work"), color=ScheduleStreamColor.BLUE
        ),
        as_user=as_user,
    )
    return result.new_schedule_stream.ref_id


async def an_event_in_day(
    world: World,
    schedule_stream_ref_id: EntityId,
    start_date: str = "2026-06-15",
    *,
    as_user: EntityId | None = None,
) -> ScheduleEventInDayCreateResult:
    """An event of an hour in a stream, with its block."""
    return await world.execute(
        ScheduleEventInDayCreateUseCase,
        ScheduleEventInDayCreateArgs(
            schedule_stream_ref_id=schedule_stream_ref_id,
            name=ScheduleEventInDayName("Stand-up"),
            start_date=ADate.from_str(start_date),
            start_time_in_day=TimeInDay.from_parts(9, 0),
            duration_mins=60,
            buffer_before_mins=None,
            buffer_after_mins=None,
        ),
        as_user=as_user,
    )


async def an_event_full_days(
    world: World,
    schedule_stream_ref_id: EntityId,
    start_date: str = "2026-06-15",
    duration_days: int = 2,
    *,
    as_user: EntityId | None = None,
) -> ScheduleEventFullDaysCreateResult:
    """An event of whole days in a stream, with its block."""
    return await world.execute(
        ScheduleEventFullDaysCreateUseCase,
        ScheduleEventFullDaysCreateArgs(
            schedule_stream_ref_id=schedule_stream_ref_id,
            name=ScheduleEventFullDaysName("Conference"),
            start_date=ADate.from_str(start_date),
            duration_days=duration_days,
        ),
        as_user=as_user,
    )


async def a_habit(world: World, *, as_user: EntityId | None = None) -> Habit:
    """A new daily habit, with nothing optional set."""
    result = await world.execute(
        HabitCreateUseCase,
        HabitCreateArgs(
            name=HabitName("Run"),
            period=RecurringTaskPeriod.DAILY,
            aspect_ref_id=None,
            chapter_ref_id=None,
            goal_ref_id=None,
            time_plan_ref_id=None,
            time_plan_activity_kind=None,
            time_plan_activity_feasability=None,
            is_key=False,
            eisen=Eisen.REGULAR,
            difficulty=Difficulty.EASY,
            actionable_from_day=None,
            actionable_from_month=None,
            due_at_day=None,
            due_at_month=None,
            skip_rule=None,
            repeats_strategy=None,
            repeats_in_period_count=None,
            stack_ref_id=None,
            schedulability=None,
            scheduling_event_duration_mins=None,
            scheduling_event_count=None,
        ),
        as_user=as_user,
    )
    return result.new_habit


async def a_habit_stack(world: World, habit_ref_ids: list[EntityId]) -> EntityId:
    """The id of a new daily stack of habits."""
    result = await world.execute(
        HabitStackCreateUseCase,
        HabitStackCreateArgs(
            name=HabitStackName("Morning"),
            period=RecurringTaskPeriod.DAILY,
            habit_ref_ids=habit_ref_ids,
            aspect_ref_id=None,
            chapter_ref_id=None,
            goal_ref_id=None,
        ),
    )
    return result.new_habit_stack.ref_id


async def a_chore_stack(world: World, chore_ref_ids: list[EntityId]) -> EntityId:
    """The id of a new weekly stack of chores."""
    result = await world.execute(
        ChoreStackCreateUseCase,
        ChoreStackCreateArgs(
            name=ChoreStackName("Cleaning"),
            period=RecurringTaskPeriod.WEEKLY,
            chore_ref_ids=chore_ref_ids,
            aspect_ref_id=None,
            chapter_ref_id=None,
            goal_ref_id=None,
        ),
    )
    return result.new_chore_stack.ref_id


async def a_big_plan_block(world: World) -> TimeEventInDayBlock:
    """A new big plan, put in the calendar for an hour on 16 June."""
    big_plan = await a_big_plan(world)
    result = await world.execute(
        TimeEventInDayBlockCreateForBigPlanUseCase,
        TimeEventInDayBlockCreateForBigPlanArgs(
            big_plan_ref_id=big_plan.ref_id,
            start_date=ADate.from_str("2026-06-16"),
            start_time_in_day=TimeInDay.from_parts(9, 0),
            duration_mins=60,
            buffer_before_mins=None,
            buffer_after_mins=None,
        ),
    )
    return result.new_time_event
