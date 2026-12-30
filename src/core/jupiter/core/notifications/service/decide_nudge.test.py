"""Tests for deciding whether to nudge a user."""

import pytest
from jupiter.core.apps.habits.testing.builders import a_habit, tasks_of
from jupiter.core.apps.vacations.testing.builders import a_vacation
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.features import UserFeature, WorkspaceFeature
from jupiter.core.gamification.testing.builders import do_a_task_on
from jupiter.core.notifications.notification import Notification
from jupiter.core.notifications.notification_kind import NotificationKind
from jupiter.core.notifications.service.decide_nudge import DecideNudgeService
from jupiter.core.notifications.service.say_habits_of_the_day import (
    SayHabitsOfTheDayService,
)
from jupiter.core.testing.world import World
from jupiter.core.users.sub.device.testing.builders import register
from jupiter.core.users.use_case.change_feature_flags import (
    UserChangeFeatureFlagsArgs,
    UserChangeFeatureFlagsUseCase,
)
from jupiter.framework.update_action import UpdateAction

_HABITS = NotificationKind.HABITS_OF_THE_DAY
_STREAK = NotificationKind.STREAK_LAST_CALL


async def _decide(world: World, kind: NotificationKind) -> Notification | None:
    user = await world.user()
    async with world.uow() as uow:
        return await DecideNudgeService(world.global_properties.hosting).do_it(
            uow, user, kind, world.time.get_current_time()
        )


async def _with_gamification(world: World, *features: UserFeature) -> None:
    await world.execute(
        UserChangeFeatureFlagsUseCase,
        UserChangeFeatureFlagsArgs(feature_flags=set(features)),
    )


async def _with_something_to_say(world: World) -> None:
    """A habit left today, and a streak of three days that ends tonight."""
    await _with_gamification(world, UserFeature.GAMIFICATION)
    await do_a_task_on(world, 15, 16, 17)
    world.time.advance(days=1)
    await register(world)
    await a_habit(world, "Read", period=RecurringTaskPeriod.DAILY)


async def test_each_kind_says_its_own_thing(world: World) -> None:
    """The habits of the day, and the streak."""
    await _with_something_to_say(world)

    habits, streak = await _decide(world, _HABITS), await _decide(world, _STREAK)

    assert habits is not None
    assert habits.title == "1 habit left today"
    assert streak is not None
    assert streak.title == "Your 3-day streak ends at midnight"


async def test_a_kind_goes_with_its_feature(world: World) -> None:
    """Without habits or gamification there is nothing to say about them."""
    await _with_something_to_say(world)
    await world.set_workspace_feature(WorkspaceFeature.HABITS, False)
    await _with_gamification(world)

    assert await _decide(world, _HABITS) is None
    assert await _decide(world, _STREAK) is None


@pytest.mark.parametrize("kind", list(NotificationKind))
async def test_nobody_is_nudged_on_vacation(
    world: World, kind: NotificationKind
) -> None:
    """Not even about a habit they have a task for."""
    await _with_something_to_say(world)
    await a_vacation(world, start_date="2026-06-18", end_date="2026-06-20")

    assert await _decide(world, kind) is None


async def test_a_read_only_account_is_left_alone(world: World) -> None:
    """Its user couldn't mark anything as done."""
    await register(world)
    habit = await a_habit(world, "Read", period=RecurringTaskPeriod.DAILY)
    assert await _decide(world, _HABITS) is not None

    # The trial is long over, and the habit has a task for today all the same.
    world.time.advance(days=60)
    await register(world)
    (task,) = await tasks_of(world, habit)
    async with world.uow() as uow:
        await uow.get_for(InboxTask).save(
            task.update(
                world.domain_context(),
                name=UpdateAction.do_nothing(),
                status=UpdateAction.do_nothing(),
                is_key=UpdateAction.do_nothing(),
                actionable_date=UpdateAction.do_nothing(),
                due_date=UpdateAction.change_to(world.time.get_current_date()),
                eisen=UpdateAction.do_nothing(),
                difficulty=UpdateAction.do_nothing(),
            )
        )
        assert (
            await SayHabitsOfTheDayService().do_it(
                uow,
                await world.user(),
                await world.workspace(),
                world.time.get_current_time(),
            )
            is not None
        )

    assert await _decide(world, _HABITS) is None
