"""Tests for creating a habit."""

import pytest
from jupiter.core.apps.habits.sub.habit.name import HabitName
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.habit.use_case.create import HabitCreateUseCase
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_stack,
    habit_create_args,
    habit_stack_link,
    tasks_of,
)
from jupiter.core.apps.life_plan.root import LifePlan
from jupiter.core.apps.life_plan.sub.aspects.root import AspectRepository
from jupiter.core.apps.life_plan.testing.builders import (
    a_chapter,
    a_goal,
    an_aspect,
)
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.apps.time_plans.testing.builders import a_weekly_time_plan
from jupiter.core.apps.time_plans.use_case.create import (
    TimePlanCreateArgs,
    TimePlanCreateUseCase,
)
from jupiter.core.common.recurring_task_due_at_day import RecurringTaskDueAtDay
from jupiter.core.common.recurring_task_period import (
    RecurringTaskPeriod,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.timezone import Timezone
from jupiter.core.features import WorkspaceFeature
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import (
    World,
)
from jupiter.core.users.testing.timezones import (
    NEW_YORK,
    NEW_YORK_EVENING,
    SYDNEY,
    SYDNEY_MORNING,
    move_to,
)
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import UnavailableForContextError


async def test_stores_the_habit_under_the_root_aspect(world: World) -> None:
    """Without an aspect, a habit goes under the root one of the life plan."""
    result = await world.execute(HabitCreateUseCase, habit_create_args(is_key=True))

    async with world.uow() as uow:
        habit = await uow.get_for(Habit).load_by_id(result.new_habit.ref_id)
        life_plan = await uow.get_for(LifePlan).load_by_parent(world.workspace_ref_id)
        root_aspect = await uow.get(AspectRepository).load_root_aspect(life_plan.ref_id)
    assert habit.name == HabitName("Read a book")
    assert habit.gen_params.period == RecurringTaskPeriod.WEEKLY
    assert habit.is_key
    assert not habit.suspended
    assert habit.aspect_ref_id == root_aspect.ref_id
    assert result.new_time_plan_activity is None


async def test_generates_the_inbox_task_for_this_period(world: World) -> None:
    """A new habit gets its task for the current week straight away."""
    result = await world.execute(HabitCreateUseCase, habit_create_args())

    async with world.uow() as uow:
        inbox_tasks = await uow.get_for(InboxTask).find_all_generic(
            parent_ref_id=None,
            allow_archived=False,
            owner=EntityLink.std(NamedEntityTag.HABIT.value, result.new_habit.ref_id),
        )
    assert len(inbox_tasks) == 1
    assert str(inbox_tasks[0].name).startswith("Read a book")


async def test_an_aspect_needs_the_life_plan_feature(world: World) -> None:
    """Without the life plan, a habit cannot be put under an aspect."""
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await world.execute(
            HabitCreateUseCase, habit_create_args(aspect_ref_id=EntityId("1"))
        )


async def test_a_habit_joins_a_stack_of_its_period(world: World) -> None:
    """A stack of another period is refused."""
    weekly = await a_habit_stack(world)
    monthly = await a_habit_stack(
        world, "Monthly cleaning", period=RecurringTaskPeriod.MONTHLY
    )

    result = await world.execute(
        HabitCreateUseCase, habit_create_args(stack_ref_id=weekly.ref_id)
    )

    assert result.new_habit.stack_ref_id == weekly.ref_id
    with pytest.raises(InputValidationError, match="period"):
        await world.execute(
            HabitCreateUseCase, habit_create_args(stack_ref_id=monthly.ref_id)
        )


async def test_a_stack_shared_from_another_workspace_is_refused(world: World) -> None:
    """A habit and its stack are in the same workspace."""
    bob = await another_user(world)
    bobs_stack = await a_habit_stack(world, "Bob's cleaning", as_user=bob)
    await invite(
        world,
        habit_stack_link(bobs_stack),
        world.user_ref_id,
        level=AccessLevel.WRITER,
        as_user=bob,
    )

    with pytest.raises(InputValidationError, match="not in the workspace"):
        await world.execute(
            HabitCreateUseCase, habit_create_args(stack_ref_id=bobs_stack.ref_id)
        )


async def test_a_chapter_or_goal_must_be_of_the_aspect(world: World) -> None:
    """The one given, or the root one."""
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)

    result = await world.execute(
        HabitCreateUseCase,
        habit_create_args(
            aspect_ref_id=aspect.ref_id,
            chapter_ref_id=chapter.ref_id,
            goal_ref_id=goal.ref_id,
        ),
    )

    assert result.new_habit.chapter_ref_id == chapter.ref_id
    with pytest.raises(InputValidationError, match="Chapter does not belong"):
        await world.execute(
            HabitCreateUseCase, habit_create_args(chapter_ref_id=chapter.ref_id)
        )
    with pytest.raises(InputValidationError, match="Goal does not belong"):
        await world.execute(
            HabitCreateUseCase, habit_create_args(goal_ref_id=goal.ref_id)
        )


async def test_a_habit_made_in_a_time_plan_is_planned_with_its_tasks(
    world: World,
) -> None:
    """The habit, and its task for the week, are both in the plan."""
    time_plan_ref_id = await a_weekly_time_plan(world)

    result = await world.execute(
        HabitCreateUseCase,
        habit_create_args(
            time_plan_ref_id=time_plan_ref_id,
            time_plan_activity_kind=TimePlanActivityKind.FINISH,
            time_plan_activity_feasability=TimePlanActivityFeasability.MUST_DO,
        ),
    )

    assert result.new_time_plan_activity is not None
    async with world.uow() as uow:
        activities = await uow.get_for(TimePlanActivity).find_all(time_plan_ref_id)
    assert {it.target.the_type for it in activities} == {
        NamedEntityTag.HABIT.value,
        "InboxTask",
    }


async def test_a_time_plan_needs_an_activity_kind_and_feasability(
    world: World,
) -> None:
    """Else it is not known how it is planned."""
    time_plan_ref_id = await a_weekly_time_plan(world)

    with pytest.raises(InputValidationError, match="kind"):
        await world.execute(
            HabitCreateUseCase, habit_create_args(time_plan_ref_id=time_plan_ref_id)
        )
    with pytest.raises(InputValidationError, match="feasability"):
        await world.execute(
            HabitCreateUseCase,
            habit_create_args(
                time_plan_ref_id=time_plan_ref_id,
                time_plan_activity_kind=TimePlanActivityKind.FINISH,
            ),
        )


async def test_only_daily_or_weekly_plans_take_habits(world: World) -> None:
    """A monthly one is refused."""
    monthly = await world.execute(
        TimePlanCreateUseCase,
        TimePlanCreateArgs(
            right_now=world.time.get_current_date(),
            period=RecurringTaskPeriod.MONTHLY,
        ),
    )

    with pytest.raises(InputValidationError, match="daily or weekly"):
        await world.execute(
            HabitCreateUseCase,
            habit_create_args(time_plan_ref_id=monthly.new_time_plan.ref_id),
        )


@pytest.mark.parametrize("field", ["chapter_ref_id", "goal_ref_id"])
async def test_a_chapter_or_goal_needs_the_life_plan_feature(
    world: World, field: str
) -> None:
    """Like an aspect."""
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await world.execute(
            HabitCreateUseCase, habit_create_args(**{field: EntityId("1")})
        )


async def test_a_task_outside_the_plan_is_left_out_of_it(world: World) -> None:
    """A day's plan on Monday has none of a week's task for the weekend."""
    monday = await world.execute(
        TimePlanCreateUseCase,
        TimePlanCreateArgs(
            right_now=world.time.get_current_date(), period=RecurringTaskPeriod.DAILY
        ),
    )
    weekly = RecurringTaskPeriod.WEEKLY

    result = await world.execute(
        HabitCreateUseCase,
        habit_create_args(
            time_plan_ref_id=monday.new_time_plan.ref_id,
            time_plan_activity_kind=TimePlanActivityKind.FINISH,
            time_plan_activity_feasability=TimePlanActivityFeasability.MUST_DO,
            actionable_from_day=RecurringTaskDueAtDay.build(weekly, 6),
            due_at_day=RecurringTaskDueAtDay.build(weekly, 7),
        ),
    )

    async with world.uow() as uow:
        activities = await uow.get_for(TimePlanActivity).find_all(
            monday.new_time_plan.ref_id
        )
        [task] = await uow.get_for(InboxTask).find_all_generic(
            parent_ref_id=None,
            allow_archived=False,
            owner=EntityLink.std(NamedEntityTag.HABIT.value, result.new_habit.ref_id),
        )
    assert task.actionable_date is not None
    assert task.actionable_date.day == 20
    assert [it.target.the_type for it in activities] == [NamedEntityTag.HABIT.value]


@pytest.mark.parametrize(
    ("timezone", "right_now", "today"),
    [
        (NEW_YORK, NEW_YORK_EVENING, "2026-06-30"),
        (SYDNEY, SYDNEY_MORNING, "2026-07-01"),
    ],
)
async def test_a_daily_one_gets_its_task_for_the_day_it_is_for_the_user(
    world: World, timezone: Timezone, right_now: Timestamp, today: str
) -> None:
    """Which is another than in UTC."""
    await move_to(world, timezone)
    world.time.set(right_now)

    habit = await a_habit(world, period=RecurringTaskPeriod.DAILY)

    assert [task.due_date for task in await tasks_of(world, habit)] == [
        ADate.from_str(today)
    ]
